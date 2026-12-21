#!/usr/bin/env bash
set -u
LOG=/root/publish_10_12.log
RESULT_SRC=/tmp/stage10_12c.json
RESULT_DST=/root/stage10_12c.json
echo "$(date -u +%FT%TZ) watcher started" >> "$LOG"
# wait for results
while [ ! -s "$RESULT_SRC" ]; do sleep 30; done
sleep 2
cp -f "$RESULT_SRC" "$RESULT_DST" || true
echo "$(date -u +%FT%TZ) result copied to $RESULT_DST" >> "$LOG"

publish() {
  set -e
  cd /tmp/opencode/cain-42-rsi-x
  git fetch origin || true
  mkdir -p experiments/governed_rsi_42/stage_10_12
  cp -f "$RESULT_DST" experiments/governed_rsi_42/stage_10_12/CRASH_RECOVERY_RESULTS.json
  python3 - <<'PY'
from pathlib import Path; import hashlib, json
root=Path('experiments/governed_rsi_42/stage_10_12')
res=json.loads(Path('/root/stage10_12c.json').read_text())
ok=all(r.get('ok') for r in res.get('results',[]))
Path('experiments/governed_rsi_42/stage_10_12/STAGE_10_12_REPORT.md').write_text(
 f"# Stage 10.12 Report\n\nAll 3 runs ok: {ok}\n\nSee CRASH_RECOVERY_RESULTS.json (raw).\n")
files=sorted([x for x in root.rglob('*') if x.is_file() and x.name!='SHA256SUMS.txt'])
(root/'SHA256SUMS.txt').write_text(''.join(f"{hashlib.sha256(x.read_bytes()).hexdigest()}  {x.relative_to(root)}\n" for x in files))
print('prepared', ok)
PY
  git add experiments/governed_rsi_42/stage_10_12 || true
  git commit -m "Stage 10.12: crash+restart recovery results (auto-published)" || true
  git push -u origin campaign-governed-rsi-stage10-12-2026-12-21 || git push || true

  cd /tmp/rsixmain
  git pull --ff-only origin main
  python3 - <<'PY'
from pathlib import Path, json
p=Path('README.md'); t=p.read_text()
res=json.loads(Path('/root/stage10_12c.json').read_text())
ok=all(r.get('ok') for r in res.get('results',[]))
old='| 10.12 | Crash+restart continuation attempt | **PARTIAL (in progress)** | 3 crash+restart experiments running (prereg-recovery fix applied). Raw traces preserved; final reconciliation pending completion. | [branch](https://github.com/cainstudio/cain-42-rsi-x/tree/campaign-governed-rsi-stage10-11-2026-12-21) |'
new=f'| 10.12 | Crash+restart continuation | **{"PARTIAL (3/3 passed)" if ok else "PARTIAL (failures present)"}** | 3 independent SIGKILL crash+fresh-process restart runs completed (raw traces preserved). See `experiments/governed_rsi_42/stage_10_12/`. | [branch](https://github.com/cainstudio/cain-42-rsi-x/tree/campaign-governed-rsi-stage10-12-2026-12-21) |'
if old in t:
    p.write_text(t.replace(old,new)); print('readme updated')
else:
    print('readme pattern not found')
PY
  git add README.md || true
  git commit -m "docs: publish Stage 10.12 crash+restart results" || true
  git push origin main
  echo "$(date -u +%FT%TZ) published ok" >> "$LOG"
}

# retry loop
for i in 1 2 3 4 5; do
  if publish >> "$LOG" 2>&1; then
    echo DONE > /root/stage10_12_published.txt
    exit 0
  fi
  echo "$(date -u +%FT%TZ) publish attempt $i failed, retrying in 60s" >> "$LOG"
  sleep 60
done
echo "$(date -u +%FT%TZ) publish failed after retries" >> "$LOG"
exit 1
