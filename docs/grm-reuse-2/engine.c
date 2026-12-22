/* Four guarded shortlists, public candidate scoring and charged online checks.
   The proposal and bid functions have no access to input rows or expected outputs. */
#include <math.h>
#include <string.h>
#include <stdint.h>
#define API __declspec(dllexport)
#define W 80
#define N 128
#define STOP 26
static const int cap[4]={26,48,80,26};
API int propose(int mask, int length,const int *tie,const int *pair,const double *left,const double *right,int *lists,double *best,int *n) {
 for(int k=0;k<4;k++)if(mask&(1<<k)){
  int m=0;
  int *q=lists+k*W;
  double *score=best+k*W;
  const double *s=left+4200*k,*r=right+140*k;
  for(int j=0;j<length;j++){
   int i=tie[j],h=pair[2*i];if(s[h]<-1e6)continue;
   double v=s[h]+r[pair[2*i+1]];
   if(m==cap[k] && v<=score[m-1])continue;
   int z=(m<cap[k]?m++:m-1);
   while(z && v>score[z-1]){score[z]=score[z-1];q[z]=q[z-1];z--;}
   q[z]=i;score[z]=v;
  }
  n[k]=m;
 }
 return 0;
}
API int predict(const double *model,int trees,int n,const float *f,int dim,double *out){
 for(int i=0;i<n;i++){
  double sum=model[0];
  for(int k=0;k<trees;k++){
   int ix=(int)model[k+1];const double *p=model+1+trees+5*ix;
   while(p[0]>=0){ix=(int)(f[i*dim+(int)p[0]]<=p[1]?p[2]:p[3]);p=model+1+trees+5*ix;}
   sum+=p[4];
  }
  out[i]=1./(1.+exp(-sum));
 }
 return 0;
}
static int op(int a,int b,int k){
 return k==0?a+b:k==1?a*b:k==2?(a<b?a:b):k==3?(a>b?a-b:0):(b>a?b-a:0);
}
static int probe(const int *pair,const int *t,const int *z,const int *y,int choice){
 int j=choice/5,k=choice%5;
 const int *a=t+24*pair[2*j],*b=z+24*pair[2*j+1];
 for(int i=0;i<24;i++)if(op(a[i],b[i],k)!=y[i])return 0;
 return 1;
}
/* Training only. Every distinct pair pays all five operations to obtain its hit count. */
API int training(const int *pair,const int *t,const int *z,const int *y,const int *proposal,int n,int *out){
 for(int i=0;i<n;i++)for(int j=0;j<5;j++)out[i*5+j]=probe(pair,t,z,y,proposal[i]*5+j);
 return n*5;
}
static int known(const int *seen,int n,int k){
 for(int j=0;j<n;j++)if(seen[j]==k)return 1;
 return 0;
}
/* B,H,R,D,E. q contains the final lane order, probability follows that order.
   Multiple streams may propose the same pair. A full block uses all five
   distinct operations, unless the first compatible candidate or the cap ends it. */
API int act(int method,int limit,const int *pair,const int *t,const int *z,const int *y,const int *ops,
            const int *q,const double *prob,const int *size,int *ids,int *lane,int *where,int *dups,int assemble){
 int prior=0,used=0,pos[4]={0},seen[STOP],m=0;
 if(limit<1||limit>N||method<0||method>4)return -1;
 while(used<limit){
  int ch=method==0?0:method==1?3:-1;
  if(method>=2){
   int total=method==3?2:3;
   for(int k=0;k<total;k++){
    while(pos[k]<size[k] && known(seen,m,q[k*W+pos[k]])){pos[k]++;dups[k]++;}
   }
   if(method==2){
    for(int v=1;v<=3;v++){
     int k=(prior+v)%3;
     if(pos[k]<size[k]){prior=k;ch=k;break;}
    }
   }else{
    double value=-1.;
    /* Compare attainable mean probabilities of the next 1..4 distinct pairs.
       Only the head is eligible. No complete output has been inspected. */
    for(int j=1;j<=3;j++){
     int k=j%3;if(k>=total)continue;
     double sum=0.;int h=0;
     for(int i=pos[k];i<size[k]&&h<4;i++)if(!known(seen,m,q[k*W+i])){
      sum+=prob[k*W+i];h++;
      if(sum/h>value){ch=k;value=sum/h;}
     }
    }
   }
  }
  if(ch<0||pos[ch]>=size[ch]||m>=STOP)return -2;
  int r=pos[ch]++,j=q[ch*W+r];seen[m++]=j;
  for(int i=0;i<5 && used<limit;i++){
   int id=j*5+ops[5*j+i];
   ids[used]=id;lane[used]=ch;where[used]=r;
   used++;
   if(!assemble && probe(pair,t,z,y,id))return used;
  }
 }
 return 0;
}
