#!/usr/bin/env python3
"""Verify a simple evidence manifest (SHA-256 content hashes).

This provides local integrity/provenance checks, not scientific correctness.
Manifest format:
{"artifacts":[{"path":"relative/path","sha256":"..."}, ...], "metadata":{...}}
"""
from __future__ import annotations
import hashlib, json, os, sys

def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path,'rb') as f:
        for chunk in iter(lambda: f.read(1024*1024), b''):
            h.update(chunk)
    return h.hexdigest()

def verify_manifest(manifest_path: str) -> dict:
    base = os.path.dirname(os.path.abspath(manifest_path))
    m = json.load(open(manifest_path))
    results = []
    ok = True
    for a in m.get('artifacts', []):
        p = os.path.join(base, a['path'])
        if not os.path.exists(p):
            results.append({'path':a['path'],'ok':False,'reason':'missing'})
            ok = False; continue
        got = sha256_file(p)
        want = a.get('sha256')
        good = got == want
        results.append({'path':a['path'],'ok':good,'expected':want,'actual':got})
        ok = ok and good
    return {'manifest': manifest_path, 'ok': ok, 'n': len(results), 'results': results}

def build_manifest(paths: list[str], base: str, metadata: dict | None = None) -> dict:
    arts = []
    for p in sorted(paths):
        rel = os.path.relpath(p, base)
        arts.append({'path': rel.replace('\\','/'), 'sha256': sha256_file(p), 'bytes': os.path.getsize(p)})
    return {'metadata': metadata or {}, 'artifacts': arts}

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print('usage: verify_evidence.py MANIFEST.json | --build BASE OUT.json FILE...'); sys.exit(2)
    if sys.argv[1] == '--build':
        base, out = sys.argv[2], sys.argv[3]
        m = build_manifest(sys.argv[4:], base)
        json.dump(m, open(out,'w'), indent=2)
        print(f'WROTE {out} artifacts={len(m["artifacts"])}')
        sys.exit(0)
    r = verify_manifest(sys.argv[1])
    print(json.dumps(r, indent=2))
    sys.exit(0 if r['ok'] else 1)
