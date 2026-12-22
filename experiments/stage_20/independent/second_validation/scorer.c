/* Blind re-implementation of Stage 19 scoring, written from SPEC.md only (rsi19.c and indep19.py not read).
   stdin, one job per line: cls n B nbest nmed rtype obj id lo0 lo1 b0 b1 m0 m1 noise scale seed nruns lenS toks.. lenF toks..
   programs are postfix; token = o<k> operator, s<k> slot, c<value> constant. stdout: mean score, %.17g
   build: gcc -O2 -ffp-contract=off -o scorer scorer.c -lm */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <math.h>
typedef uint64_t u64; typedef struct {int k, i; double c;} Tok; typedef struct {int n; Tok t[64];} P;
static const u64 GA=0x9E3779B97F4A7C15ull;
static u64 mix(u64 z){z=(z^z>>30)*0xBF58476D1CE4E5B9ull; z=(z^z>>27)*0x94D049BB133111EBull; return z^z>>31;}
static u64 H(u64 a,u64 b){return mix((a^b)+GA);} static u64 H3(u64 a,u64 b,u64 c){return H(H(a,b),c);} static u64 H4(u64 a,u64 b,u64 c,u64 d){return H(H3(a,b,c),d);}
static double U(u64 h){return (double)(h>>11)/9007199254740992.0;} static double nx(u64*k){*k+=GA; return U(mix(*k));}
static double clip(double x){return x<0?0:x>1?1:x;}
static double lg(double x){double y=1+x; int e; double m=frexp(y,&e); if(m<0x1.6A09E667F3BCDp-1){m*=2;e--;} double s=(m-1)/(m+1),z=s*s;
  double p=1+z*(1.0/3+z*(1.0/5+z*(1.0/7+z*(1.0/9+z*(1.0/11+z*(1.0/13+z*(1.0/15))))))); return e*0.6931471805599453+(2*s)*p;}
enum{M_,PP,W_,T_,R_,BB,N_,U_,SD,TS};
static double ev(const P*g,const double*v){double s[64],r; int k=0; for(int q=0;q<g->n;q++){const Tok*t=&g->t[q]; if(t->k==1){s[k++]=v[t->i];continue;} if(t->k==2){s[k++]=t->c;continue;}
  double z=s[k-1],y=k>1?s[k-2]:0; switch(t->i){
  case 0:r=sqrt(fabs(z));k-=1;break; case 1:r=lg(fabs(z));k-=1;break; case 2:r=-z;k-=1;break; case 3:r=fabs(z)<=1e-9?0:1/z;k-=1;break;
  case 4:r=y+z;k-=2;break; case 5:r=y-z;k-=2;break; case 6:r=y*z;k-=2;break; case 7:r=fabs(z)<=1e-9?y:y/z;k-=2;break; case 8:r=y<z?y:z;k-=2;break; case 9:r=y>z?y:z;k-=2;break;
  default:r=s[k-3]>0?y:z;k-=3;} s[k++]=isfinite(r)?r:0;} return s[0];}
typedef struct{int cls,n,B,nb,nm,rt,obj;u64 id;double lo0,lo1,b0,b1,m0,m1,noise,scale;}F;
static void slots(double*v,u64 rk,int step,int i,double w,double p,int B,int n){double m=(w+1)/(p+2);u64 h=H4(rk,3,step,i);double z=0;for(int b=0;b<4;b++)z+=(double)(h>>16*b&65535)*0x1p-16; z=(z-2)*1.7320508075688772;
  v[M_]=m;v[PP]=p;v[W_]=w;v[T_]=step+1;v[R_]=B-step;v[BB]=B;v[N_]=n;v[U_]=U(H4(rk,1,step,i));v[SD]=sqrt(m*(1-m)/(p+1));v[TS]=clip(m+sqrt(m*(1-m)/(p+3))*z);}
static double bandit(const F*f,u64 key,const P*S,const P*Fi){static double q[4096],w[4096],dec[4096];static int perm[4096],c[4096];int n=f->n;u64 k=H3(key,11,f->id);double best=0,sum=0,v[10];
  for(int i=0;i<n;i++){q[i]=f->lo0+(f->lo1-f->lo0)*nx(&k);perm[i]=i;w[i]=0;c[i]=0;dec[i]=1;}
  for(int i=0;i<f->nb+f->nm;i++){int j=i+(int)floor(nx(&k)*(n-i)),t=perm[i];perm[i]=perm[j];perm[j]=t;}
  for(int i=0;i<f->nb;i++)q[perm[i]]=f->b0+(f->b1-f->b0)*nx(&k);
  for(int i=f->nb;i<f->nb+f->nm;i++){double x=f->m0+(f->m1-f->m0)*nx(&k);if(x>q[perm[i]])q[perm[i]]=x;}
  for(int i=0;i<n;i++)if(q[i]>best)best=q[i];
  u64 rk=H3(key,22,0);
  for(int s=0;s<f->B;s++){int a=0;double bs=0;for(int i=0;i<n;i++){slots(v,rk,s,i,w[i],c[i],f->B,n);double x=ev(S,v);if(!i||x>bs){bs=x;a=i;}}
    u64 h=H4(rk,2,a,c[a]);double p=clip(q[a]+(2*U(h)-1)*f->noise*0.3),u=U(H(h,7)),r;
    r=f->rt==0?u<p:f->rt==1?clip(q[a]+(2*u-1)*f->scale):f->rt==2?u<p*f->scale:u<p*dec[a]; dec[a]*=f->scale; w[a]+=r;c[a]++;sum+=q[a];}
  if(f->obj)return sum/f->B/best;
  int a=-1;double bs=0;for(int i=0;i<n;i++)if(c[i]){slots(v,rk,f->B,i,w[i],c[i],f->B,n);double x=ev(Fi,v);if(a<0||x>bs||(x==bs&&c[i]>c[a])){a=i;bs=x;}} return q[a]/best;}
static double pack(const F*f,u64 key,const P*S){int fill[256],cnt[256],nb=0;long tot=0;u64 k=H4(key,11,f->id,0);double v[10];
  for(int t=0;t<f->B;t++){double x=f->lo0+(f->lo1-f->lo0)*nx(&k);if(nx(&k)<f->scale)x=f->b0+(f->b1-f->b0)*nx(&k);int X=(int)floor(100*x+0.5);if(X<1)X=1;tot+=X;
    int pos=0,a=-1;double bs=0;for(int i=0;i<=nb;i++){int nw=i==nb;if(nw&&nb>=256)break;if(!nw&&(fill[i]+X>100||pos>=127))continue;double fl=nw?0:fill[i];
      v[M_]=(100-fl-X)/100;v[PP]=nw?0:cnt[i];v[W_]=fl/100;v[SD]=nw;v[T_]=t+1;v[R_]=f->B-t;v[BB]=f->B;v[N_]=nb;v[TS]=X/100.0;v[U_]=U(H4(key,1,t,pos));double y=ev(S,v);if(!pos||y>bs){bs=y;a=i;}pos++;}
    if(a==nb){fill[nb]=0;cnt[nb++]=0;}fill[a]+=X;cnt[a]++;}
  return (double)((tot+99)/100)/nb;}
static double tard(const F*f,u64 key,const P*S){int n=f->n;double pr[512],wt[512],du[512],v[10],Ps=0,W=0,now=0,T=0;int done[512]={0};u64 k=H4(key,11,f->id,0);
  for(int i=0;i<n;i++){pr[i]=f->lo0+(f->lo1-f->lo0)*nx(&k);wt[i]=f->b0+(f->b1-f->b0)*nx(&k);Ps+=pr[i];W+=wt[i];}for(int i=0;i<n;i++)du[i]=Ps*(f->m0+(f->m1-f->m0)*nx(&k));
  for(int l=n;l;l--){int a=-1;double bs=0,rem=0;for(int i=0;i<n;i++)if(!done[i])rem+=pr[i];
    for(int i=0;i<n;i++)if(!done[i]){v[M_]=wt[i];v[PP]=pr[i];v[W_]=du[i];v[R_]=du[i]-now-pr[i];v[TS]=wt[i]/pr[i];v[T_]=now;v[BB]=Ps;v[N_]=l;v[SD]=rem/l;v[U_]=U(H4(key,1,l,i));double y=ev(S,v);if(a<0||y>bs){bs=y;a=i;}}
    now+=pr[a];done[a]=1;if(now>du[a])T+=wt[a]*(now-du[a]);}
  return 1-T/(W*Ps);}
static int rd(P*p){char b[64];if(scanf("%d",&p->n)!=1||p->n<1||p->n>64)return 0;for(int i=0;i<p->n;i++){if(scanf("%63s",b)!=1)return 0;p->t[i].k=b[0]=='o'?0:b[0]=='s'?1:2;p->t[i].i=atoi(b+1);p->t[i].c=b[0]=='c'?strtod(b+1,0):0;}return 1;}
int main(){F f;P S,Fi;u64 seed;int nr;while(scanf("%d %d %d %d %d %d %d %lu %lf %lf %lf %lf %lf %lf %lf %lf %lu %d",&f.cls,&f.n,&f.B,&f.nb,&f.nm,&f.rt,&f.obj,&f.id,&f.lo0,&f.lo1,&f.b0,&f.b1,&f.m0,&f.m1,&f.noise,&f.scale,&seed,&nr)==18){
  if(!rd(&S)||!rd(&Fi)||f.n>4096||(f.cls==2&&f.n>512)||f.cls<0||f.cls>2){fprintf(stderr,"bad job\n");return 2;}u64 b=H3(seed,0x7247,102);double s=0;
  for(int i=0;i<nr;i++){u64 k=H(b,i);s+=f.cls==0?bandit(&f,k,&S,&Fi):f.cls==1?pack(&f,k,&S):tard(&f,k,&S);}printf("%.17g\n",s/nr);}return 0;}
