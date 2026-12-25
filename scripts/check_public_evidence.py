#!/usr/bin/env python3
"""Refuse confidential material in a public evidence folder.

    python3 scripts/check_public_evidence.py FOLDER [--fingerprints PRIVATE_FILE]
    python3 scripts/check_public_evidence.py --make-fingerprints PRIVATE_FILE PROTECTED_FOLDER...

FOLDER needs a DISCLOSURE.json that gives every file one class: PUBLIC, SANITIZED_PUBLIC, CONFIDENTIAL or WITHHELD.
A file without a class, a file of the last two classes, and a class without its file are all refused, and so are keys,
tokens, private paths, mail addresses, archives and links. Findings name the file and the rule, never the text found.

Fingerprints are hashes of six following lines of protected source. The file stays with the owner and is never published.
Without it, copied protected code is not looked for, and the output says so. Rewritten code is never found this way.
"""
import argparse, gzip, hashlib, json, re, sys
from pathlib import Path

ALLOWED, REFUSED = {"PUBLIC", "SANITIZED_PUBLIC"}, {"CONFIDENTIAL", "WITHHELD"}
RULES = {
    "private_key": re.compile(rb"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "token": re.compile(rb"\b(gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16}|sk-[A-Za-z0-9_-]{20,}|xox[abprs]-[A-Za-z0-9-]{10,})"),
    "private_path": re.compile(rb"(/root/|/home/[a-z_][\w-]*/|/Users/[A-Za-z]|/tmp/claude|[A-Z]:\\Users\\)"),
    "mail_address": re.compile(rb"\b[\w.+-]+@(?!users\.noreply\.github\.com|noreply\.|example\.)[\w-]+\.(com|net|org|io|dev|ai)\b"),
}
WINDOW = 6


def windows(text):
    lines = [re.sub(r"\s+", "", line) for line in text.splitlines()]
    lines = [line for line in lines if len(line) > 3 and not line.startswith("#")]
    for i in range(len(lines) - WINDOW + 1):
        block = "\n".join(lines[i:i + WINDOW])
        if len(block) > 80:  # short blocks such as import lists occur everywhere
            yield hashlib.sha256(block.encode()).hexdigest()


def content(path):
    raw = path.read_bytes()
    return gzip.decompress(raw) if path.suffix == ".gz" else raw


def check(folder, fingerprints=None):
    folder, problems = Path(folder), []
    try:
        classes = json.loads((folder / "DISCLOSURE.json").read_text())["files"]
    except (OSError, ValueError, KeyError, TypeError):
        return ["DISCLOSURE.json: missing or unreadable"]
    found = {str(p.relative_to(folder)): p for p in sorted(folder.rglob("*")) if (p.is_file() or p.is_symlink()) and "__pycache__" not in p.parts}
    problems += [f"{n}: classified but missing" for n in classes if n not in found]
    for name, path in found.items():
        kind = classes.get(name)
        if kind not in ALLOWED:
            problems.append(f"{name}: " + (f"class {kind} must not be here" if kind in REFUSED else "not classified"))
        if path.is_symlink() or path.suffix in (".zip", ".tar", ".tgz", ".7z", ".whl", ".pyc", ".so", ".sqlite3", ".db"):
            problems.append(f"{name}: links, archives, databases and compiled files are refused"); continue
        try:
            data = content(path)
        except (OSError, EOFError):
            problems.append(f"{name}: unreadable"); continue
        problems += [f"{name}: {rule}" for rule, pattern in RULES.items() if pattern.search(data)]
        if fingerprints and any(w in fingerprints for w in windows(data.decode(errors="replace"))):
            problems.append(f"{name}: contains protected code")
    return problems


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder", nargs="+", type=Path); ap.add_argument("--fingerprints", type=Path); ap.add_argument("--make-fingerprints", type=Path)
    a = ap.parse_args()
    if a.make_fingerprints:
        marks = sorted({w for f in a.folder for p in f.rglob("*.py") for w in windows(p.read_text(errors="replace"))})
        a.make_fingerprints.write_text("\n".join(marks) + "\n"); a.make_fingerprints.chmod(0o600)
        print(f"{len(marks)} fingerprints written"); return 0
    marks = set(a.fingerprints.read_text().split()) if a.fingerprints else None
    problems = [f"{f}/{p}" for f in a.folder for p in check(f, marks)]
    print("\n".join(problems) or "OK: every file is classified and nothing confidential was found")
    print(f"protected code: {'compared with ' + str(len(marks)) + ' fingerprints' if marks else 'NOT CHECKED, no fingerprints given'}")
    return bool(problems)


if __name__ == "__main__":
    raise SystemExit(main())
