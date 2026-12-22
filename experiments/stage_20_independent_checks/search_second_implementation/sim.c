/* Third, blind implementation of the bandit scoring in SPEC.md (cls 0 only). Written from SPEC.md without reading any other source.
   usage: sim  < lines ; line: n B nbest nmed lo0 lo1 b0 b1 m0 m1 noise scale rtype obj famid seed start objvariant | S ; F */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <stdint.h>
#include <ctype.h>
typedef uint64_t u64;
#define G 0x9E3779B97F4A7C15ULL
static u64 mix(u64 z){z=(z^(z>>30))*0xBF58476D1CE4E5B9ULL;z=(z^(z>>27))*0x94D049BB133111EBULL;return z^(z>>31);}
static u64 H(u64 a,u64 b){return mix((a^b)+G);}
static double U(u64 h){return (double)(h>>11)/9007199254740992.0;}
static double nxt(u64*k){*k+=G;return U(mix(*k));}
static double clip(double x){return x<0?0:x>1?1:x;}
static double lg(double x){ x=fabs(x); double y=1+x; int K; double m=frexp(y,&K); /* m in [.5,1) */
  if(m<0x1.6A09E667F3BCDp-1){m*=2;K--;}
  double s=(m-1)/(m+1),z=s*s;
  double p=1+z*(1/3.+z*(1/5.+z*(1/7.+z*(1/9.+z*(1/11.+z*(1/13.+z*(1/15.)))))));
  return K*0.6931471805599453+(2*s)*p; }
enum{C_,V_,SQRT,LOG,NEG,INV,ADD,SUB,MUL,DIV,MIN,MAX,IFP};
static const char*vn[]={"m","p","w","t","r","B","n","u","sd","ts"};
static const char*on[]={"sqrt","log","neg","inv","add","sub","mul","div","min","max","ifpos"};
static const int ar[]={0,0,1,1,1,1,2,2,2,2,2,2,3};
typedef struct{int op,v;double c;int a[3];}N; typedef struct{N n[64];int k;}P;
static const char*q;
static int parse(P*p){ while(isspace((unsigned char)*q))q++; int me=p->k++; if(me>=40){fprintf(stderr,"too long\n");exit(2);}
  N*x=&p->n[me]; if(isdigit((unsigned char)*q)||*q=='-'||*q=='.'){char*e;x->op=C_;x->c=strtod(q,&e);q=e;return me;}
  char b[16];int l=0;while(isalpha((unsigned char)*q)&&l<15)b[l++]=*q++;b[l]=0;
  while(isspace((unsigned char)*q))q++;
  if(*q=='('){int o=-1;for(int i=0;i<11;i++)if(!strcmp(b,on[i]))o=i+2;if(o<0){fprintf(stderr,"op %s\n",b);exit(2);}
    x->op=o;q++;for(int i=0;i<ar[o];i++){int c=parse(p);p->n[me].a[i]=c;while(isspace((unsigned char)*q))q++;if(*q!=(i==ar[o]-1?')':',')){fprintf(stderr,"syntax at %s\n",q);exit(2);}q++;}return me;}
  for(int i=0;i<10;i++)if(!strcmp(b,vn[i])){x->op=V_;x->v=i;return me;} fprintf(stderr,"var %s\n",b);exit(2);}
static double ev(const P*p,int i,const double*s){const N*x=&p->n[i];double a=0,b=0,r=0;
  if(x->op==C_)return x->c; if(x->op==V_)return s[x->v];
  a=ev(p,x->a[0],s); if(x->op==IFP)return a>0?ev(p,x->a[1],s):ev(p,x->a[2],s);
  if(ar[x->op]>1)b=ev(p,x->a[1],s);
  switch(x->op){case SQRT:r=sqrt(fabs(a));break;case LOG:r=lg(a);break;case NEG:r=-a;break;case INV:r=fabs(a)<=1e-9?0:1/a;break;
   case ADD:r=a+b;break;case SUB:r=a-b;break;case MUL:r=a*b;break;case DIV:r=fabs(b)<=1e-9?a:a/b;break;case MIN:r=a<b?a:b;break;case MAX:r=a>b?a:b;}
  return isfinite(r)?r:0;}
typedef struct{int n,B,nbest,nmed;double lo0,lo1,b0,b1,m0,m1,noise,scale;int rt,obj;u64 id;}Fam;
static void slots(double*s,double p,double w,int step,int B,int n,u64 rk,int i){double m=(w+1)/(p+2);u64 h=H(H(H(rk,3),step),i);
  double z=0;for(int f=0;f<4;f++)z+=(double)((h>>(16*f))&0xFFFF)/65536.0; z=(z-2)*1.7320508075688772;
  s[0]=m;s[1]=p;s[2]=w;s[3]=step+1;s[4]=B-step;s[5]=B;s[6]=n;s[7]=U(H(H(H(rk,1),step),i));s[8]=sqrt(m*(1-m)/(p+1));s[9]=clip(m+sqrt(m*(1-m)/(p+3))*z);}
double run(const Fam*f,const P*S,const P*F,u64 key,u64 seed,int variant){
  double qv[256],w[256]={0},wear[256];int p[256]={0},perm[256],n=f->n;u64 k=H(H(key,11),f->id);
  for(int i=0;i<n;i++){qv[i]=f->lo0+(f->lo1-f->lo0)*nxt(&k);perm[i]=i;wear[i]=1;}
  int c=f->nbest+f->nmed;for(int i=0;i<c;i++){int j=i+(int)floor(nxt(&k)*(n-i));int t=perm[i];perm[i]=perm[j];perm[j]=t;}
  for(int i=0;i<f->nbest;i++)qv[perm[i]]=f->b0+(f->b1-f->b0)*nxt(&k);
  for(int i=f->nbest;i<c;i++){double v=f->m0+(f->m1-f->m0)*nxt(&k);if(v>qv[perm[i]])qv[perm[i]]=v;}
  double best=0,tot=0,s[10];for(int i=0;i<n;i++)if(qv[i]>best)best=qv[i];
  u64 rk=H(H(key,22),seed);
  for(int st=0;st<f->B;st++){int bi=0;double bv=0;for(int i=0;i<n;i++){slots(s,p[i],w[i],st,f->B,n,rk,i);double v=ev(S,0,s);if(!i||v>bv){bv=v;bi=i;}}
    u64 h=H(H(H(rk,2),bi),p[bi]);double pr=clip(qv[bi]+(2*U(h)-1)*f->noise*0.3),u2=U(H(h,7)),r;
    if(f->rt==0)r=u2<pr;else if(f->rt==1)r=clip(qv[bi]+(2*u2-1)*f->scale);else if(f->rt==2)r=u2<pr*f->scale;else r=u2<pr*wear[bi];
    tot+=variant?qv[bi]*wear[bi]:qv[bi]; wear[bi]*=f->scale;p[bi]++;w[bi]+=r;}
  if(f->obj==1)return tot/f->B/best;
  int ch=-1;double cv=0;for(int i=0;i<n;i++)if(p[i]){slots(s,p[i],w[i],f->B,f->B,n,rk,i);double v=ev(F,0,s);if(ch<0||v>cv||(v==cv&&p[i]>p[ch])){cv=v;ch=i;}}
  return qv[ch]/best;}
double truth(const Fam*f,const P*S,const P*F,u64 seed,int variant){double a=0;u64 k=H(H(seed,0x7247),102);for(int i=0;i<2000;i++)a+=run(f,S,F,H(k,i),0,variant);return a/2000;}
#ifndef LIB
int main(void){static char L[65536];while(fgets(L,sizeof L,stdin)){Fam f;unsigned long long id,seed;int var,off;
  if(sscanf(L,"%d %d %d %d %lf %lf %lf %lf %lf %lf %lf %lf %d %d %llu %llu %d | %n",&f.n,&f.B,&f.nbest,&f.nmed,&f.lo0,&f.lo1,&f.b0,&f.b1,&f.m0,&f.m1,&f.noise,&f.scale,&f.rt,&f.obj,&id,&seed,&var,&off)<17){fprintf(stderr,"bad line\n");return 2;}
  f.id=id;P S={.k=0},F={.k=0};q=L+off;parse(&S);while(*q==' '||*q==';')q++;parse(&F);printf("%.17g\n",truth(&f,&S,&F,seed,var));}}
#endif
