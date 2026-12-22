"""Separate calibration of the frozen decision rule (vectorised numpy/scipy; no campaign code). usage: calib.py OUT.json NSIM"""
import json,sys,os; os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np; from scipy import stats
N=int(sys.argv[2]); g=np.random.default_rng(20201222); F=48; SES=.0035
def T(D):
    n,R,F=D.shape; m=D.mean((1,2)); rm=D.mean(2); fm=D.mean(1); a=F*rm.var(1,ddof=1); b=R*fm.var(1,ddof=1)
    e=((D-rm[:,:,None]-fm[:,None,:]+m[:,None,None])**2).sum((1,2))/((R-1)*(F-1)); v=a+b-e; hi=np.maximum(a,b); fl=v<=hi
    df=np.where(fl,np.where(a>=b,R-1,F-1),np.maximum(1,v*v/(a*a/(R-1)+b*b/(F-1)+e*e/((R-1)*(F-1))))); v=np.where(fl,hi,v); se=np.sqrt(v/(R*F)); return m,se,df,stats.t.sf(m/se,df)
shapes={'normal':lambda s:g.standard_normal(s),'exp_right':lambda s:g.exponential(size=s)-1,'exp_left':lambda s:1-g.exponential(size=s),'t3_heavy':lambda s:g.standard_t(3,size=s)/3**.5,
 'rare_loss_5pct':lambda s:(lambda x:(.05-x)/(.0475**.5))((g.random(s)<.05).astype(float)),'rare_loss_20pct':lambda s:(lambda x:(.2-x)/.4)((g.random(s)<.2).astype(float))}
var={'rep':(.004,.0005,.004),'fam':(.0005,.004,.004),'both':(.003,.003,.008),'noise':(0,0,.008)}
out=[]
for R in (8,10,12,16,20,24):
    for sn,S in shapes.items():
        for vn,(sr,sf,se_) in var.items():
            k5=dec=cov95=cov99=0; done=0
            while done<N:
                n=min(500,N-done); D=sr*S((n,R,1))+sf*S((n,1,F))+se_*S((n,R,F)); m,se,df,p=T(D); done+=n
                k5+=(p<.05).sum(); dec+=((p<.005)).sum(); cov95+=(abs(m/se)<stats.t.ppf(.975,df)).sum(); cov99+=(abs(m/se)<stats.t.ppf(.995,df)).sum()
            out.append(dict(R=R,shape=sn,var=vn,n=N,type1_at_05=k5/N,false_at_ci99_rule=dec/N,cov95=cov95/N,cov99=cov99/N))
# winner's curse: mean estimate among SUPPORTED at true effect = 1, 1.5, 2 bars; and picking the best of 8 null mechanisms with and without Holm
wc=[]
for R in (10,16,24):
    for mult in (1,1.5,2,3):
        D=mult*SES+.003*g.standard_normal((N,R,1))+.003*g.standard_normal((N,1,F))+.008*g.standard_normal((N,R,F)); m,se,df,p=T(D); s=(p<.005)&(m>=SES); wc.append(dict(R=R,true=mult*SES,supported=float(s.mean()),mean_estimate_if_supported=float(m[s].mean()) if s.any() else None))
sel=[]
for R in (8,):
    P=[]
    for i in range(8): D=.003*g.standard_normal((N,R,1))+.003*g.standard_normal((N,1,F))+.008*g.standard_normal((N,R,F)); P.append(T(D)[3])
    b=np.min(P,0); sel.append(dict(R=R,best_of_8_nulls_p_below_05=float((b<.05).mean()),holm_and_ci99=float(((b*8<.05)&(b<.005)).mean())))
json.dump({'rule':'p<.05 Holm and CI99>0','calibration':out,'winners_curse':wc,'selection':sel},open(sys.argv[1],'w'),indent=1)
for r in (8,10,24):
    print('R',r); [print('  %-16s %-6s t1@.05 %.4f  ci99-rule %.4f  cov95 %.3f cov99 %.3f'%(x['shape'],x['var'],x['type1_at_05'],x['false_at_ci99_rule'],x['cov95'],x['cov99'])) for x in out if x['R']==r]
[print(x) for x in wc+sel]
