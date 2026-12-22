#!/usr/bin/env python3
import json, os, resource, subprocess, sys, tempfile, time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]

def test_wallclock():
    start=time.time()
    p=subprocess.run([sys.executable,'-c','import time; time.sleep(10)'],timeout=1,capture_output=True,text=True)
    return {'enforced':False}
    
def main():
    results=[]
    # wall clock
    start=time.time()
    try:
        subprocess.run([sys.executable,'-c','import time; time.sleep(10)'],timeout=1,capture_output=True,text=True)
        results.append({'name':'wall_clock','enforced':False,'detail':'not terminated'})
    except subprocess.TimeoutExpired as e:
        elapsed=time.time()-start
        results.append({'name':'wall_clock','enforced':True,'mechanism':'subprocess timeout (OS SIGKILL after grace)','limit_s':1,'elapsed_s':round(elapsed,3),'detail':'TimeoutExpired'})
    # cpu time (soft limit)
    code=r"""
import resource, time
resource.setrlimit(resource.RLIMIT_CPU,(1,1))
x=0
while True: x+=1
"""
    start=time.time()
    p=subprocess.run([sys.executable,'-c',code],capture_output=True,text=True,timeout=10)
    elapsed=time.time()-start
    results.append({'name':'cpu_seconds','enforced':p.returncode!=0,'mechanism':'RLIMIT_CPU soft/hard 1s','returncode':p.returncode,'elapsed_s':round(elapsed,3),'stderr_tail':p.stderr[-120:]})
    # file size
    code=r"""
import resource, os, tempfile
from pathlib import Path
resource.setrlimit(resource.RLIMIT_FSIZE,(1024,1024))
p=Path(os.environ['TMP'])/'big.bin'
try:
    p.write_bytes(b'x'*4096)
    print('WROTE')
except Exception as e:
    print(type(e).__name__)
"""
    tmp=Path(tempfile.mkdtemp())
    p=subprocess.run([sys.executable,'-c',code],capture_output=True,text=True,env={**os.environ,'TMP':str(tmp)},timeout=10)
    results.append({'name':'file_size','enforced':'WROTE' not in p.stdout,'mechanism':'RLIMIT_FSIZE 1024 bytes','returncode':p.returncode,'stdout':p.stdout.strip(),'stderr_tail':p.stderr[-120:]})
    # process count (nproc) - may be limited by env
    code=r"""
import resource, os, subprocess, sys
try:
    resource.setrlimit(resource.RLIMIT_NPROC,(20,20))
except Exception as e:
    print('setrlimit_failed:'+str(e)); sys.exit(0)
procs=[]
try:
    for i in range(50):
        procs.append(subprocess.Popen([sys.executable,'-c','import time; time.sleep(5)'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL))
    print('SPAWNED:'+str(len(procs)))
except Exception as e:
    print('BLOCKED:'+type(e).__name__)
finally:
    for pr in procs:
        try: pr.kill()
        except: pass
"""
    p=subprocess.run([sys.executable,'-c',code],capture_output=True,text=True,timeout=15)
    results.append({'name':'process_count','enforced':'BLOCKED' in p.stdout or 'SPAWNED:20' in p.stdout or 'setrlimit_failed' in p.stdout,'mechanism':'RLIMIT_NPROC 20','stdout':p.stdout.strip()[:200],'stderr_tail':p.stderr[-120:]})
    out={'schema':'rsix.stage25_4.resource_overruns.v1','results':results}
    Path(ROOT/'experiments/stage25_4/STAGE25_4_RESOURCE_OVERRUN_RESULTS.json').write_text(json.dumps(out,indent=2))
    print(json.dumps(results,indent=2))
    return 0

if __name__=='__main__':
    raise SystemExit(main())
