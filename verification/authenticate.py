#!/usr/bin/env python3
"""Check that every file here is exactly the commit published on GitHub, before any other code in this folder runs.

The commit id comes from outside this folder: asked from GitHub now, or given with --commit by a reviewer who got it
elsewhere. The Git tree id is then computed from the files on disk (names, bytes, executable bits, symlinks) and compared
with that commit. An edited, missing or extra file, a rewritten commit or an older version all fail.

Limit: a forger can also replace this script. Run the copy from a fresh clone on the folder you want to check (see QUICK_VERIFY.md).
Exit 0 authentic, 1 not authentic, 3 could not be checked. Standard library and git only.
"""
import argparse, hashlib, json, os, re, stat, subprocess, sys
from pathlib import Path

URL, REF = "https://github.com/cainstudio/cain-42-rsi-x.git", "refs/heads/main"


def obj(kind, data):
    return hashlib.sha1(kind.encode() + b" " + str(len(data)).encode() + b"\0" + data).hexdigest()


def tree_id(folder, top=True):
    rows = []
    for e in os.scandir(folder):
        if top and e.name == ".git":
            continue
        name, st = os.fsencode(e.name), e.stat(follow_symlinks=False)
        if stat.S_ISLNK(st.st_mode):
            mode, oid, key = b"120000", obj("blob", os.fsencode(os.readlink(e.path))), name
        elif stat.S_ISDIR(st.st_mode):
            mode, oid, key = b"40000", tree_id(e.path, False), name + b"/"
            if oid is None:                         # Git never records one, so it cannot be a published folder
                raise ValueError(f"empty folder: {e.path}")
        elif stat.S_ISREG(st.st_mode):
            mode, key = (b"100755" if st.st_mode & 0o100 else b"100644"), name
            oid = obj("blob", Path(e.path).read_bytes())
        else:
            raise ValueError(f"not an ordinary file: {e.path}")
        rows.append((key, mode + b" " + name + b"\0" + bytes.fromhex(oid)))
    return obj("tree", b"".join(r for _, r in sorted(rows))) if rows or top else None


def git(*args, cwd="/"):
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": "/nonexistent", "GIT_CONFIG_GLOBAL": "/dev/null",
           "GIT_CONFIG_SYSTEM": "/dev/null", "GIT_TERMINAL_PROMPT": "0", "GIT_NO_REPLACE_OBJECTS": "1"}
    return subprocess.run(["git", *args], cwd=cwd, env=env, capture_output=True, timeout=60)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default="."); ap.add_argument("--commit", "--expected-commit", help="full commit id obtained outside this folder")
    a = ap.parse_args(); root = Path(a.root).resolve()

    def done(code, **k):
        print(json.dumps({"authentic": code == 0, **k})); return code
    if a.commit:
        want, source = a.commit.lower(), "given by the reviewer"
    else:
        r = git("ls-remote", URL, REF)
        row = r.stdout.decode().split()
        if r.returncode or len(row) != 2 or row[1] != REF:
            return done(3, reason="GitHub could not be asked; give --commit with an id you obtained elsewhere")
        want, source = row[0], f"live {REF} on GitHub"
    if not re.fullmatch(r"[0-9a-f]{40}", want):
        return done(1, reason="not a full commit id")
    r = git("-c", f"safe.directory={root}", "-C", str(root), "cat-file", "commit", want)
    if r.returncode:
        return done(1, commit=want, source=source, reason="this folder does not contain that commit: it is altered, a different version or out of date")
    if obj("commit", r.stdout) != want:
        return done(1, commit=want, source=source, reason="the stored commit does not match its id")
    tree = r.stdout.split(b"\n", 1)[0].decode().removeprefix("tree ")
    head = git("-c", f"safe.directory={root}", "-C", str(root), "rev-parse", "HEAD").stdout.decode().strip()
    if head != want:
        return done(1, commit=want, source=source, reason=f"HEAD is {head}, a different version")
    try:
        same = tree_id(root) == tree
    except (OSError, ValueError) as e:
        return done(1, commit=want, source=source, reason=str(e))
    if not same:
        return done(1, commit=want, source=source, reason="files on disk differ from the commit (edited, missing or extra)")
    return done(0, commit=want, source=source, tree=tree)


if __name__ == "__main__":
    sys.exit(main())
