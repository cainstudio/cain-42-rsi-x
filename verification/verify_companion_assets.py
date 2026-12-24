#!/usr/bin/env python3
"""Verify public companion release bytes against their pinned Git source trees."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tarfile
import zipfile


def git(checkout, *args):
    return subprocess.check_output(["git", "-C", str(checkout), *args])


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def collect(names, prefix, read):
    found = {}
    for path in names:
        if path.startswith(prefix) and not path.endswith("/"):
            key = path.removeprefix(prefix)
            if key in found:
                raise ValueError(f"duplicate archive member: {path}")
            found[key] = read(path)
    return found


def verify(row, workspace):
    repo, tag, commit, distribution, package, manifest_pin = row
    work = workspace / repo
    work.mkdir()
    checkout = work / "source"
    url = f"https://github.com/cainstudio/{repo}"
    subprocess.run(["git", "-c", "credential.helper=", "-c", "advice.detachedHead=false",
                    "clone", "--quiet", "--depth=1", "--single-branch", "--branch", tag,
                    "--", url + ".git", str(checkout)], check=True,
                   env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
    if git(checkout, "rev-parse", "HEAD").decode().strip() != commit:
        raise ValueError("the tagged commit differs from the recorded public pin")
    bundle = f"{distribution}-{tag.removeprefix('v')}"
    wheel = f"{bundle}-py3-none-any.whl"
    sdist = f"{bundle}.tar.gz"
    for asset in ("SHA256SUMS.txt", wheel, sdist):
        subprocess.run(["curl", "--disable", "--proto", "=https", "--proto-redir", "=https",
                        "--fail", "--silent", "--show-error", "--location", "--max-time", "60",
                        "--output", str(work / asset), f"{url}/releases/download/{tag}/{asset}"], check=True)
    listing = work / "SHA256SUMS.txt"
    if digest(listing) != manifest_pin:
        raise ValueError("the published checksums differ from the recorded GitHub asset digest")
    entries = {}
    for line in listing.read_text().splitlines():
        expected, asset = line.split(maxsplit=1)
        name = asset.removeprefix("*").removeprefix("./")
        if name in entries:
            raise ValueError(f"duplicate published checksum: {name}")
        entries[name] = expected
    digests = {name: digest(work / name) for name in (wheel, sdist)}
    if any(entries.get(name) != value for name, value in digests.items()):
        raise ValueError("a release archive does not match its published checksum")
    prefix = f"src/{package}/"
    paths = git(checkout, "ls-tree", "-r", "--name-only", "-z", commit, "--", prefix)
    source = collect((p.decode() for p in paths.split(b"\0") if p), prefix,
                     lambda p: git(checkout, "cat-file", "blob", f"{commit}:{p}"))
    if not source:
        raise ValueError("tagged source package is empty")
    with zipfile.ZipFile(work / wheel) as archive:
        wheel_payload = collect(archive.namelist(), f"{package}/", archive.read)
    with tarfile.open(work / sdist, "r:gz") as archive:
        sdist_payload = collect((m.name for m in archive if m.isfile()), f"{bundle}/{prefix}",
                                lambda p: archive.extractfile(p).read())
    if wheel_payload != source or sdist_payload != source:
        raise ValueError("the packaged module tree differs from the tagged source")
    return {"repository": repo, "tag": tag, "commit": commit, "release": f"{url}/releases/tag/{tag}",
            "manifest_sha256": manifest_pin, "assets": digests, "identical_module_files": len(source)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, required=True, help="new directory outside the source checkout")
    args = parser.parse_args()
    entries = json.loads(Path(__file__).with_name("companion_releases.json").read_text())
    workspace = args.workspace.resolve()
    workspace.mkdir(mode=0o700)
    failed = False
    for entry in entries:
        try:
            report = verify(entry, workspace)
        except (OSError, ValueError, subprocess.SubprocessError, zipfile.BadZipFile, tarfile.TarError) as error:
            report = {"repository": entry[0], "tag": entry[1], "error": str(error)}
            failed = True
        print(json.dumps(report), flush=True)
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
