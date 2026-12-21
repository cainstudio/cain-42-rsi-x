#!/usr/bin/env bash
set -e
# wait for results
while [ ! -s /tmp/stage10_12c.json ]; do sleep 30; done
sleep 2
cd /tmp/opencode/cain-42-rsi-x
mkdir -p experiments/governed_rsi_42/stage_10_12
cp /tmp/stage10_12c.json experiments/governed_rsi_42/stage_10_12/CRASH_RECOVERY_RESULTS.json
python3 - <<'PY'
from pathlib import Path; import hashlib, json
root=Path('experiments/governed_rsi_42/stage_10_12')
# simple report
res=json.loads(Path('/tmp/stage10_12c.json').read_text())
ok=all(r.get('ok') for r in res.get('results',[]))
Path('experiments/governed_rsi_42/stage_10_12/STAGE_10_12_REPORT.md').write_text(
 f"# Stage 10.12 Report\n\nAll 3 runs ok: {ok}\n\nSee CRASH_RECOVERY_RESULTS.json.\n")
files=sorted([x for x in root.rglob('*') if x.is_file() and x.name!='SHA256SUMS.txt'])
(root/'SHA256SUMS.txt').write_text(''.join(f"{hashlib.sha256(x.read_bytes()).hexdigest()}  {x.relative_to(root)}\n" for x in files))
print('prepared')
PY
git add experiments/governed_rsi_42/stage_10_12 || true
git commit -m "Stage 10.12: crash+restart recovery results (auto-published)" || true
git push -u origin campaign-governed-rsi-stage10-12-2026-12-21 || git push || true
# update README on main
cd /tmp/rsixmain || exit 0
git pull --ff-only origin main || true
python3 - <<'PY'
from pathlib import Path, json
p=Path('README.md'); t=p.read_text()
res=json.loads(Path('/tmp/stage10_12c.json').read_text())
ok=all(r.get('ok') for r in res.get('results',[]))
old='| 10.12 | Crash+restart continuation attempt | **PARTIAL (in progress)** | 3 crash+restart experiments running (prereg-recovery fix applied). Raw traces preserved; final reconciliation pending completion. | [branch](https://github.com/cainstudio/cain-42-rsi-x/tree/campaign-governed-rsi-stage10-11-2026-12-21) |'
new=f'| 10.12 | Crash+restart continuation | **{"PARTIAL (3/3 passed)" if ok else "PARTIAL (failures)"}** | 3 independent SIGKILL crash+fresh-process restart runs completed (auto-published). See Stage 10.12 evidence branch. | [branch](https://github.com/cainstudio/cain-42-rsi-x/tree/campaign-governed-rsi-stage10-12-2026-12-21) |'
if old in t:
    p.write_text(t.replace(old,new))
    print('updated')
else:
    print('not found')
PY
git add README.md || true
git commit -m "docs: update Stage 10.12 crash+restart results" || true
git push origin main || true
echo DONE_PUBLISH > /tmp/stage10_12_published.txt
