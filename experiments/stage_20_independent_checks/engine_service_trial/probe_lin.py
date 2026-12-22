import re
s=open("/root/stage20-gov/probe_calls.py").read()
i=s.index("C=json.loads"); j=s.index("P=collections.Counter()")
s=s[:i]+'''led=Led(O,10**10,{"rep":0,"test":True}); t=time.time()
class Stop(BaseException): pass
_r=Led.reserve
def lim(s,n):
    if time.time()-t>45: raise Stop
    _r(s,n)
Led.reserve=lim
try: meta19.train_replicate(0,T,F.dev_families(),led,"probe-salt",mechanisms=False,report=lambda o:None)
except Stop: pass
'''+s[j:]
s=s.replace('print("calls"','print("exact differences approved-(budget+truth):",sorted({round(x,6) for x in D_})[:6]); print("calls"').replace("def flush():\n    if cur: ","D_=[]\ndef flush():\n    if cur: D_.append(cur['n']-cur['b']-cur['t']); ")
exec(compile(s,"p","exec"))
