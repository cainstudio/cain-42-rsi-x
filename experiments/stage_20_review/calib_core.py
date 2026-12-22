import numpy as np; from scipy import stats
def T(D):
    n,R,F=D.shape; m=D.mean((1,2)); rm=D.mean(2); fm=D.mean(1); a=F*rm.var(1,ddof=1); b=R*fm.var(1,ddof=1)
    e=((D-rm[:,:,None]-fm[:,None,:]+m[:,None,None])**2).sum((1,2))/((R-1)*(F-1)); v=a+b-e; hi=np.maximum(a,b); fl=v<=hi
    df=np.where(fl,np.where(a>=b,R-1,F-1),np.maximum(1,v*v/(a*a/(R-1)+b*b/(F-1)+e*e/((R-1)*(F-1))))); v=np.where(fl,hi,v); se=np.sqrt(v/(R*F)); return m,se,df,stats.t.sf(m/se,df)
