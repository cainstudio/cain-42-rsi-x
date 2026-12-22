"""Power and error of P3-type contrasts, the transplant chain and the four-quarter rule. Separate code. usage: power2.py OUT NSIM SD_REP SD_FAM SD_CELL"""
import json,sys; import numpy as np; from scipy import stats; from calib_core import T
N=int(sys.argv[2]); sr,sf,sc=map(float,sys.argv[3:6]); B=.0035; F=48; g=np.random.default_rng(5); out=[]
def snaps(R,inc,n):   # five snapshots S0,S2,S4,S6,C sharing replicate/family/cell noise per arm: SDs refer to a DIFFERENCE, so each arm gets SD/sqrt2
    q=2**-.5; X=[]; mu=0
    for i,d in enumerate([0]+list(inc)):
        mu+=d; X.append(mu+(q*sr*g.standard_normal((n,R,1)) if i else 0)+q*sf*g.standard_normal((n,1,F))+q*sc*(g.standard_normal((n,1,F)) if i==0 else g.standard_normal((n,R,F))))
    return X
def quarters(R,inc):
    k=0; done=0
    while done<N:
        n=min(250,N-done); X=snaps(R,inc,n); P=[];M=[]
        for a,b in zip(X[1:],X): m,se,df,p=T(np.broadcast_to(a-b,(n,R,F)) if (a-b).shape!=(n,R,F) else a-b); P.append(p); M.append(m)
        P=np.array(P); M=np.array(M); o=np.sort(P,0); holm=(o*np.array([4,3,2,1])[:,None]).max(0)<.05; k+=(holm&(P<.005).all(0)&(M>=B).all(0)).sum(); done+=n
    return k/N
for R in (10,12,16,20,24):
    one={}
    for mult in (1,1.5,2,3):
        D=mult*B+sr*g.standard_normal((N,R,1))+sf*g.standard_normal((N,1,F))+sc*g.standard_normal((N,R,F)); m,se,df,p=T(D); one[mult]=(float(((p<.005)).mean()),float(((p<.005)&(m>=B)).mean()))
    out.append(dict(R=R,single_contrast_detect_and_SUPPORTED=one,quarters_all_true={m:quarters(R,[m*B]*4) for m in (1,1.5,2,3)},quarters_plateau_last_zero=quarters(R,[6*B,3*B,3*B,0]),quarters_jump_then_plateau=quarters(R,[8*B,0,0,0]))); print(json.dumps(out[-1]),flush=True)
json.dump(dict(sd_rep=sr,sd_fam=sf,sd_cell=sc,n=N,table=out),open(sys.argv[1],'w'),indent=1)
