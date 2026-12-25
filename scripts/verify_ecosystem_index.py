import json, hashlib, sys
from pathlib import Path
root=Path(__file__).resolve().parent.parent
idx=json.loads((root/'integrations/ECOSYSTEM_EVIDENCE_INDEX.json').read_text())
errs=[]
for name,sysinfo in idx['systems'].items():
    for k,c in sysinfo.get('artifact_checks',{}).items():
        p=Path(c['path'])
        if c['exists'] != p.exists():
            errs.append(f'{name}.{k} exists mismatch')
        if p.exists() and p.is_file():
            h=hashlib.sha256(p.read_bytes()).hexdigest()
            if c['sha256']!=h: errs.append(f'{name}.{k} hash mismatch')
        if not c['exists']:
            # only LSD atlas readme is expected? LSD has no source; others should exist
            if name != 'LSD_ENGINE':
                errs.append(f'{name}.{k} missing')
# LSD must be marked as missing source honestly
lsd=idx['systems']['LSD_ENGINE']
if lsd.get('path') is not None: errs.append('LSD path should be None/missing')
if 'missing_dependency' not in lsd: errs.append('LSD missing_dependency not documented')
out={'ok':len(errs)==0,'errors':errs,'systems':list(idx['systems'].keys())}
print(json.dumps(out,indent=2))
sys.exit(0 if not errs else 1)
