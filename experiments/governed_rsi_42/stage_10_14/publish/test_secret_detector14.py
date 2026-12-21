#!/usr/bin/env python3
"""Tests for secret_detector14.py. All secrets are SYNTHETIC, generated at runtime,
never written to the repository and never printed (results show only case ids).

  python3 -I test_secret_detector14.py --out RESULTS.json

Groups
  E  extraction from shell-history lines (quoted/unquoted/escaped/short/attached/=)
  P  positive exact detection through a registry (incl. JSON-escaped transcripts)
  N  negatives (no false match on near-misses / substrings / other secrets)
  F  fail-closed behaviour (unparseable secret-bearing lines, bad registries)
  A  adversarial: the cases the 82195df G4 check missed, shown missed by a faithful
     re-implementation of that check and caught by the new detector
"""
import hashlib
import json
import os
import secrets
import stat
import string
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import secret_detector14 as D  # noqa: E402

ALNUM = string.ascii_letters + string.digits


def rnd(n, alphabet=ALNUM + "!%^*_+-.,~"):
    return "".join(secrets.choice(alphabet) for _ in range(n))


res = []


def case(cid, ok, note=""):
    res.append({"id": cid, "pass": bool(ok), "note": note})
    print(f"{cid} {'PASS' if ok else 'FAIL'} {note}", flush=True)


def make_registry(td, pw_list, line_list=(), mode=0o600):
    key = secrets.token_bytes(32)
    mac = lambda s: __import__("hmac").new(key, s.encode(), hashlib.sha256).hexdigest()  # noqa: E731
    d = {"hmac_key": key.hex(), "entries": [{"id": f"S{i}", "kind": "password", "hmac": mac(p)} for i, p in enumerate(pw_list)],
         "line_fpr10": {hashlib.sha256(l.encode()).hexdigest()[:10]: f"L{i}" for i, l in enumerate(line_list)}}
    p = Path(td) / f"reg_{secrets.token_hex(4)}.json"
    p.write_text(json.dumps(d))
    os.chmod(p, mode)
    return p


def old_g4_password_check(data: bytes, line_fprs10):
    """Faithful re-implementation of publish14.secret_scan at 82195df (password part):
    split into words, hash each WORD, compare with fingerprints of whole LINES."""
    import re
    split_re = re.compile(rb"[\s\"'=:,;()\[\]{}<>`]+")
    for w in split_re.split(data):
        if 6 <= len(w) <= 128 and hashlib.sha256(w).hexdigest()[:10] in line_fprs10:
            return True
    return False


def main():
    out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else None
    S = rnd(14)
    short = rnd(4, ALNUM)
    sp = rnd(5) + " " + rnd(5)          # contains a space
    qt = rnd(4) + "'" + rnd(4)          # contains a single quote
    dq = rnd(4) + '"' + rnd(3) + "$" + rnd(2)  # double quote and dollar
    # --- E: extraction
    E = [
        ("E01 sshpass -p quoted", f"sshpass -p '{S}' ssh root@10.0.0.1", S),
        ("E02 sshpass -p unquoted", f"sshpass -p {S} ssh root@10.0.0.1", S),
        ("E03 sshpass -pATTACHED", f"sshpass -p{S} ssh -o StrictHostKeyChecking=no root@h", S),
        ("E04 mysql -pATTACHED", f"mysql -uroot -p{S} -e 'select 1'", S),
        ("E05 --password=VALUE", f"tool --password={S} --host x", S),
        ("E06 --password VALUE dq", f'tool --password "{S}"', S),
        ("E07 env assignment", f"DB_PASSWORD={S} ./run.sh", S),
        ("E08 export quoted", f'export GITHUB_TOKEN="{S}"', S),
        ("E09 echo | sudo -S", f"echo '{S}' | sudo -S systemctl restart x", S),
        ("E10 echo unquoted | sudo -S", f"echo {S} | sudo -S true", S),
        ("E11 URL user-info", f"git clone https://user:{S}@example.com/r.git", S),
        ("E12 curl -u", f"curl -u admin:{S} https://example.com/api", S),
        ("E13 chpasswd", f"echo root:{S} | chpasswd", S),
        ("E14 short secret (4)", f"sshpass -p {short} ssh h", short),
        ("E15 escaped space", "sshpass -p " + sp.replace(" ", "\\ ") + " ssh h", sp),
        ("E16 quoted with space", f"sshpass -p '{sp}' ssh h", sp),
        ("E17 single quote via dq", f'sshpass -p "{qt}" ssh h', qt),
        ("E18 dq+dollar inside sq", f"sshpass -p '{dq}' ssh h", dq),
        ("E19 tab and trailing ws", f"sshpass\t-p\t{S}\t ssh h   ", S),
        ("E20 leading-space history line", f"  sshpass -p {S} ssh h", S),
        ("E21 bare secret typed at prompt", f"{S}", S),
        ("E22 bare short secret typed at prompt", f"{short}", short),
        ("E23 secret as URL user name (git remote)", f"\turl = https://{S}@github.com/org/repo.git", S),
        ("E24 git remote x-access-token form", f"\turl = https://x-access-token:{S}@github.com/org/repo", S),
    ]
    for cid, line, want in E:
        c, err = D.extract_candidates(line)
        case(cid, want in c and err is None, "extracted" if want in c else "NOT extracted")
    # --- P / N / A through a registry
    with tempfile.TemporaryDirectory() as td:
        lines = [l for _, l, _ in E]
        reg_p = make_registry(td, [S, short, sp, qt, dq], line_list=lines)
        reg = D.load_registry(reg_p)
        for cid, line, want in E:
            f, e = D.scan_bytes((line + "\n").encode(), reg)
            case("P" + cid[1:3] + " detect " + cid[4:], bool(f) and not e, f"{len(f)} finding(s)")
        jl = json.dumps({"type": "tool_result", "content": "history:\n 501  " + E[0][1] + "\n 502  ls\n"}).encode()
        f, e = D.scan_bytes(jl, reg)
        case("P21 JSON-escaped transcript line", any(x[1] == "password" for x in f) and not e)
        f, e = D.scan_bytes(f"see notes: the value {S} was used".encode(), reg)
        case("P22 secret in prose (token match)", any(x[1] == "password" for x in f))
        f, e = D.scan_bytes(f'{{"pw":"{short}"}}'.encode(), reg)
        case("P23 short secret inside JSON", any(x[1] == "password" for x in f))
        f, e = D.scan_bytes(("x" * 1000 + f"\r\nsshpass -p {S} ssh h\r\n").encode(), reg)
        case("P24 CRLF line endings", bool(f) and not e)
        # negatives
        other = rnd(14)
        f, e = D.scan_bytes(f"sshpass -p '{other}' ssh root@h".encode(), reg)
        case("N01 different secret same command", not f and not e)
        f, e = D.scan_bytes(f"prefix{S}suffix and {S[:-1]} and {S}x".encode(), reg)
        case("N02 near-misses/substrings not matched", not f)
        f, e = D.scan_bytes(b"The password must be rotated; see docs/CREDENTIAL_CONTAINMENT.md (it's pending).", reg)
        case("N03 prose mentioning passwords is clean", not f and not e)
        f, e = D.scan_bytes(b"sshpass -p REDACTED ssh root@h\nexport TOKEN=<REDACTED:fpr>", reg)
        case("N04 redacted placeholders are clean", not f and not e)
        f, e = D.scan_bytes(S.upper().encode() if S.upper() != S else (S + "Q").encode(), reg)
        case("N05 case-changed secret not matched (exact only)", not f)
        # fail closed
        f, e = D.scan_bytes(f"sshpass -p '{S} ssh h".encode(), reg)
        case("F01 unbalanced quote on secret-bearing line -> error, still detected", bool(e) and bool(f))
        f, e = D.scan_bytes(f"sshpass -p '{other} ssh h".encode(), reg)
        case("F02 unparseable secret-bearing line w/o match -> error (fail closed)", bool(e) and not f)
        f, e = D.scan_bytes(b"it's a plain sentence with an apostrophe", reg)
        case("F03 non-secret-bearing unbalanced quote -> no error", not e)
        bad = Path(td) / "bad.json"; bad.write_text("{not json"); os.chmod(bad, 0o600)
        try:
            D.load_registry(bad); ok = False
        except D.RegistryError:
            ok = True
        case("F04 malformed registry -> RegistryError", ok)
        wr = make_registry(td, [S], mode=0o644)
        try:
            D.load_registry(wr); ok = False
        except D.RegistryError:
            ok = True
        case("F05 world-readable registry refused", ok)
        try:
            D.load_registry(Path(td) / "missing.json"); ok = False
        except D.RegistryError:
            ok = True
        case("F06 missing registry -> RegistryError", ok)
        empty = Path(td) / "empty.json"; empty.write_text(json.dumps({"hmac_key": secrets.token_hex(32), "entries": [], "line_fpr10": {}}))
        os.chmod(empty, 0o600)
        try:
            D.load_registry(empty); ok = False
        except D.RegistryError:
            ok = True
        case("F07 empty registry refused", ok)
        f, e = D.scan_bytes(bytes([0xff, 0xfe]) + f" sshpass -p {S} ssh".encode(), reg)
        case("F08 undecodable bytes still scanned", bool(f))
        # CLI exit codes
        import subprocess
        clean = Path(td) / "clean.txt"; clean.write_text("nothing here\n")
        dirty = Path(td) / "dirty.txt"; dirty.write_text(f"sshpass -p {S} ssh h\n")
        unp = Path(td) / "unp.txt"; unp.write_text(f"sshpass -p '{other} ssh\n")
        rc = [subprocess.run([sys.executable, "-I", str(HERE / "secret_detector14.py"), "scan", "--registry", str(reg_p), str(x)],
                             capture_output=True, text=True) for x in (clean, dirty, unp)]
        case("F09 CLI exit codes clean=0 finding=1 error=2", [r.returncode for r in rc] == [0, 1, 2], str([r.returncode for r in rc]))
        case("F10 CLI output never contains the secret", all(S not in r.stdout + r.stderr and other not in r.stdout + r.stderr for r in rc))
        # --- A: previously missed by the 82195df check
        multi = [e for e in E if " " in e[1].strip() or "\t" in e[1]]       # multi-token command lines (E01-E20)
        line_fprs = {hashlib.sha256(l.encode()).hexdigest()[:10] for _, l, _ in multi}
        missed_old, caught_new = 0, 0
        for cid, line, _ in multi:
            # the secret appears in a transcript-like context, not as the exact history line
            ctx = json.dumps({"content": f" 77  {line}\n"}).encode()
            old = old_g4_password_check(ctx, line_fprs)
            f, _ = D.scan_bytes(ctx, reg)
            missed_old += (not old)
            caught_new += bool(f)
        case("A01 old G4 check misses every transcript-embedded multi-token history line", missed_old == len(multi), f"old missed {missed_old}/{len(multi)}")
        case("A02 new detector catches every one of them", caught_new == len(multi), f"new caught {caught_new}/{len(multi)}")
        old_plain = sum(old_g4_password_check((l + "\n").encode(), line_fprs) for _, l, _ in multi)
        case("A03 old check misses even the exact multi-token history lines (word vs line hash)", old_plain == 0, f"old caught {old_plain}/{len(multi)}")
        # Documented boundary of the old check: a BARE secret line (word == line) IS matched by the
        # old check when it stands alone in plain text, but not once JSON escapes glue onto it.
        bare = rnd(12, ALNUM)
        bf = {hashlib.sha256(bare.encode()).hexdigest()[:10]}
        reg3 = D.load_registry(make_registry(td, [bare], line_list=[bare]))
        old_alone = old_g4_password_check(f"{bare}\n".encode(), bf)
        old_json = old_g4_password_check(json.dumps({"c": f"$ history\n 12  {bare}\n 13  ls"}).encode(), bf)
        new_json, _ = D.scan_bytes(json.dumps({"c": f"$ history\n 12  {bare}\n 13  ls"}).encode(), reg3)
        case("A07 boundary: old check matches a bare alnum secret alone in plain text", old_alone)
        case("A08 ...but misses it inside a JSON transcript; new detector catches it", (not old_json) and bool(new_json))
        old_short = old_g4_password_check(f"pw {short}".encode(), {hashlib.sha256(short.encode()).hexdigest()[:10]})
        f, _ = D.scan_bytes(f"pw {short}".encode(), reg)
        case("A04 short secret: old check ignores <6 chars, new detector catches", (not old_short) and bool(f))
        f, _ = D.scan_bytes((E[14][1] + "\n").encode(), reg)
        case("A05 shell-escaped secret (backslash-space) caught", bool(f))
    out_d = {"suite": "secret_detector14", "passed": sum(r["pass"] for r in res), "total": len(res), "results": res}
    if out:
        Path(out).write_text(json.dumps(out_d, indent=2) + "\n")
    print(f"SECRET_DETECTOR {out_d['passed']}/{out_d['total']}")
    return 0 if out_d["passed"] == out_d["total"] else 1


if __name__ == "__main__":
    sys.exit(main())
