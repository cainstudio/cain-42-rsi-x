#!/usr/bin/env python3
"""Stage 10.14 secret detector (replaces the defective password check of publish14 G4
at 82195df, which hashed single words but compared them with fingerprints of whole
shell-history LINES, so it could never match).

Design
  * Exact matching only, by HMAC-SHA256 under a private key. The REGISTRY (key +
    HMACs of known-compromised secrets + legacy line fingerprints) is a private
    file outside the repository (0600). No secret, and no unkeyed hash of a
    secret, is ever committed, logged or printed.
  * Candidate extraction from shell-history-like lines with a real POSIX shell
    tokenizer (shlex): quoted and unquoted values, backslash escapes, = forms,
    attached short options (-pSECRET), URL user-info, curl -u, chpasswd input,
    `echo SECRET | sudo -S`, env assignments (NAME=VALUE, export NAME=VALUE).
  * Every token of every line (any length >= 1) is also HMAC-checked, so a secret
    that appears outside a recognised command is still caught exactly.
  * JSON-escaped text (transcripts, logs) is decoded segment-wise before scanning.
  * FAIL CLOSED: a line that looks secret-bearing but cannot be tokenized is
    reported as an error (the publisher refuses on any error); an unreadable or
    malformed registry is an error; undecodable bytes are scanned as latin-1 and
    never skipped.

API
  load_registry(path) -> Registry                (raises RegistryError)
  extract_candidates(line:str) -> (set[str], error|None)
  scan_bytes(data, registry) -> (findings, errors)  findings: [(entry_id, kind, how)]
CLI
  python3 -I secret_detector14.py scan --registry R FILE...      exit 0 clean, 1 findings, 2 errors
  python3 -I secret_detector14.py enroll-lines --registry R --line-fpr10 F --source FILE --id ID
  python3 -I secret_detector14.py enroll-tokens --registry R --token-fpr12 F --source FILE --id ID
  python3 -I secret_detector14.py init --registry R
"""
import hashlib
import hmac
import json
import os
import re
import secrets
import shlex
import shutil
import sys
from pathlib import Path

SECRET_FLAGS = {"-p", "--password", "--passwd", "--pass", "--pw", "--token", "--secret", "--api-key", "--apikey",
                "--access-token", "--client-secret", "--key-password", "--passphrase", "-P"}
ATTACHED_SHORT = ("-p",)  # mysql -pSECRET, sshpass -pSECRET
NAME_RE = re.compile(r"(?i)(pass|pwd|secret|token|apikey|api_key|auth|cred|private)")
TRIGGER_RE = re.compile(r"""(?ix)
    (?:^|[\s;&|(])(?:sshpass|sudo\s+-S|chpasswd|htpasswd|mysql|mysqladmin|psql|smbclient|openssl|curl|wget|git|export|passwd)\b
  | (?:^|\s)-p\S | --pass\w*[=\s] | --token[=\s] | --secret[=\s]
  | \b[A-Za-z_]*(?:PASS|PWD|SECRET|TOKEN)[A-Za-z_]*=
  | ://[^/\s:@]+:[^@\s]+@
""")
SHELL_WORDS = {"cd", "ls", "exit", "logout", "history", "clear", "pwd", "fg", "bg", "jobs", "set", "env", "alias", "true", "false",
               "exec", "source", "help", "wait", "times", "umask", "shopt", "hash", "type", "ulimit", "su", "sudo", "top", "htop"}
JSON_ESC_RE = re.compile(r'\\(["\\/bfnrt]|u[0-9a-fA-F]{4})')


class RegistryError(Exception):
    pass


class Registry:
    def __init__(self, key: bytes, entries: list, line_fpr10: dict):
        self.key = key
        self.by_mac = {e["hmac"]: e for e in entries}
        self.line_fpr10 = line_fpr10  # {fpr10: id}  legacy whole-line fingerprints

    def mac(self, s: str) -> str:
        return hmac.new(self.key, s.encode("utf-8", "surrogatepass"), hashlib.sha256).hexdigest()


def load_registry(path) -> Registry:
    p = Path(path)
    try:
        st = p.stat()
        if st.st_mode & 0o077:
            raise RegistryError(f"registry {p} must not be group/world accessible")
        d = json.loads(p.read_text())
        key = bytes.fromhex(d["hmac_key"])
        if len(key) < 32:
            raise RegistryError("registry key too short")
        entries = d.get("entries", [])
        for e in entries:
            if not re.fullmatch(r"[0-9a-f]{64}", e.get("hmac", "")) or not e.get("id"):
                raise RegistryError("malformed registry entry")
        lf = d.get("line_fpr10", {})
        if not entries and not lf:
            raise RegistryError("empty registry")
        return Registry(key, entries, lf)
    except RegistryError:
        raise
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise RegistryError(f"cannot load registry: {type(e).__name__}")


def _unquote_loose(tok):
    if len(tok) >= 2 and tok[0] == tok[-1] and tok[0] in "'\"":
        return tok[1:-1]
    return tok.strip("'\"")


def extract_candidates(line: str):
    """Return (candidates, error). error is set when the line is secret-bearing but
    cannot be tokenized (caller must fail closed); candidates are still extracted
    with a loose fallback so a match is never missed because of the error."""
    cands = set()
    err = None
    secret_bearing = bool(TRIGGER_RE.search(line))
    # URL user-info and user:pass pairs are taken from the raw line (they survive quoting)
    for m in re.finditer(r"://([^/\s:@'\"]+):([^@\s'\"]+)@", line):
        cands.add(m.group(2))
    for m in re.finditer(r"://([^/\s:@'\"]+)@", line):  # token used as the URL user name
        cands.add(m.group(1))
    try:
        toks = shlex.split(line, comments=False, posix=True)
    except ValueError:
        if secret_bearing:
            err = "unparseable_secret_bearing_line"
        toks = [_unquote_loose(t) for t in line.split()]
    n = len(toks)
    # A history line that is a single non-command token is most often a secret typed
    # at a prompt by mistake (e.g. a password entered when no prompt was waiting).
    if n == 1 and toks[0] not in SHELL_WORDS and not shutil.which(toks[0]) and "/" not in toks[0]:
        cands.add(toks[0])
    for i, t in enumerate(toks):
        nxt = toks[i + 1] if i + 1 < n else None
        if t in SECRET_FLAGS and nxt is not None:
            cands.add(nxt)
        if "=" in t:
            k, v = t.split("=", 1)
            if k.startswith("--") and (k in SECRET_FLAGS or NAME_RE.search(k)) and v:
                cands.add(v)
            elif NAME_RE.search(k) and v and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", k):
                cands.add(v)
        for f in ATTACHED_SHORT:
            if t.startswith(f) and len(t) > len(f) and not t.startswith("--"):
                cands.add(t[len(f):])
        if t == "-u" and nxt and ":" in nxt:  # curl -u user:pass
            cands.add(nxt.split(":", 1)[1])
        if t in ("echo", "printf") and nxt is not None:
            rest = toks[i + 1:]
            if "|" in line and re.search(r"\|\s*(sudo\s+-S|passwd|chpasswd|sshpass|openssl)", line):
                for r in rest:
                    if r.startswith("-") and r in ("-n", "-e"):
                        continue
                    cands.add(r.split("|")[0])
                    break
    for m in re.finditer(r"(?:^|\s)[A-Za-z0-9_.-]+:([^\s:@|'\"]+)\s*\|\s*(?:sudo\s+)?chpasswd", line):
        cands.add(m.group(1))
    cands.discard("")
    return cands, err


JSON_STR_RE = re.compile(r'"((?:[^"\\]|\\.)*)"')


def _segments(text: str):
    for line in text.split("\n"):
        yield line
        if '"' in line and "\\" in line:
            # decode every JSON string literal exactly (transcripts / logs), then split lines
            for m in JSON_STR_RE.finditer(line):
                try:
                    dec = json.loads('"' + m.group(1) + '"')
                except ValueError:
                    continue
                if isinstance(dec, str):
                    for sub in dec.split("\n"):
                        yield sub
        if "\\" in line:
            for seg in line.split("\\n"):
                yield seg
                try:
                    yield JSON_ESC_RE.sub(lambda m: json.loads(f'"\\{m.group(1)}"'), seg)
                except ValueError:
                    yield seg


def scan_bytes(data: bytes, reg: Registry, max_bytes=256 * 1024 * 1024):
    findings, errors = [], []
    if len(data) > max_bytes:
        return findings, ["input_too_large"]
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        text = data.decode("latin-1")  # never skip undecodable input
    seen = set()
    for seg in _segments(text):
        if seg in seen:
            continue
        seen.add(seg)
        for cand in (seg, seg.rstrip("\r"), seg.strip()):
            f = hashlib.sha256(cand.encode("utf-8", "surrogatepass")).hexdigest()[:10]
            if f in reg.line_fpr10:
                findings.append((reg.line_fpr10[f], "password-line", "whole-line fingerprint"))
        cands, err = extract_candidates(seg)
        if err:
            errors.append(err)
        toks = (set(re.split(r"[\s\"'`=:,;()\[\]{}<>|&]+", seg)) | set(re.split(r"[\s\"'`]+", seg))
                | set(re.split(r"[\s\"'`=:,;()\[\]{}<>|&@/?#]+", seg)) | cands
                | {_unquote_loose(t) for t in seg.split()})
        for t in toks:
            if t:
                e = reg.by_mac.get(reg.mac(t))
                if e:
                    findings.append((e["id"], e.get("kind", "secret"), "command-value" if t in cands else "token"))
    return sorted(set(findings)), sorted(set(errors))


def _write_registry(path, d):
    p = Path(path)
    tmp = p.with_name(p.name + ".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump(d, f, indent=1, sort_keys=True)
    os.replace(tmp, p)
    os.chmod(p, 0o600)


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    cmd, a = argv[1], {}
    rest = argv[2:]
    files = []
    i = 0
    while i < len(rest):
        if rest[i].startswith("--"):
            a[rest[i]] = rest[i + 1]
            i += 2
        else:
            files.append(rest[i])
            i += 1
    reg_path = a.get("--registry")
    if cmd == "init":
        if Path(reg_path).exists():
            print("registry exists; refusing to overwrite")
            return 2
        _write_registry(reg_path, {"hmac_key": secrets.token_hex(32), "entries": [], "line_fpr10": {}})
        print("initialized")
        return 0
    if cmd in ("enroll-lines", "enroll-tokens"):
        d = json.loads(Path(reg_path).read_text())
        key = bytes.fromhex(d["hmac_key"])
        mac = lambda s: hmac.new(key, s.encode("utf-8", "surrogatepass"), hashlib.sha256).hexdigest()  # noqa: E731
        data = Path(a["--source"]).read_bytes().decode("utf-8", "replace")
        found = set()
        lines_matched = 0
        if cmd == "enroll-lines":
            target = a["--line-fpr10"]
            for seg in set(_segments(data)):
                for cand in (seg, seg.rstrip("\r"), seg.strip()):
                    if hashlib.sha256(cand.encode("utf-8", "surrogatepass")).hexdigest()[:10] == target:
                        lines_matched += 1
                        c, err = extract_candidates(cand)
                        if err:
                            print("ENROLL FAILED: matched line is unparseable (fail closed)")
                            return 2
                        found |= c
                        break
            d.setdefault("line_fpr10", {})[target] = a["--id"]
        else:
            target = a["--token-fpr12"]
            for m in re.finditer(r"(gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})", data):
                if hashlib.sha256(m.group(0).encode()).hexdigest()[:12] == target:
                    found.add(m.group(0))
            lines_matched = len(found)
        if not found:
            print(f"ENROLL FAILED: no candidate extracted for {a['--id']} (matched lines: {lines_matched}) -- fail closed")
            return 2
        existing = {e["hmac"] for e in d.get("entries", [])}
        new = [{"id": a["--id"], "kind": "password" if cmd == "enroll-lines" else "token", "hmac": mac(s)} for s in sorted(found)]
        d["entries"] = d.get("entries", []) + [e for e in new if e["hmac"] not in existing]
        _write_registry(reg_path, d)
        lens = sorted(len(s) for s in found)
        print(f"enrolled id={a['--id']} matched_lines={lines_matched} candidates={len(found)} candidate_lengths={lens}")
        return 0
    if cmd == "scan":
        try:
            reg = load_registry(reg_path)
        except RegistryError as e:
            print(f"ERROR registry: {e}")
            return 2
        worst = 0
        for f in files:
            try:
                fnd, errs = scan_bytes(Path(f).read_bytes(), reg)
            except OSError as e:
                fnd, errs = [], [f"unreadable:{e.errno}"]
            if fnd or errs:
                print(f, "findings:", fnd, "errors:", errs)
            worst = max(worst, 2 if errs else (1 if fnd else 0))
        return worst
    print("unknown command")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
