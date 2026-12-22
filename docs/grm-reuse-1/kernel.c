/* Integer executor. Only static leaf descriptors and PREVIOUS failures enter utility().
   Columns for truth, stratification, task identity or validation are not in this ABI. */
#include <stdlib.h>
#include <stdint.h>
#include <math.h>
#include <string.h>
#define API __declspec(dllexport)
static inline int op(int a,int b,int k) {
 switch(k) {case 0:return a+b;case 1:return a*b;case 2:return a<b?a:b;case 3:return a>b?a-b:0;default:return b>a?b-a:0;}
}
API void narrow(int n,const int *tab,const int *z,const int *x,const int *y,int *out) {
 int fit=0,num=0;
 for(int i=0;i<n;i++){
  const int *a=z+tab[i*3]*56,*b=x+tab[i*3+1]*56;int k=tab[i*3+2],t=0;
  while(t<56 && op(a[t],b[t],k)==y[t])t++;
  if(t>=24)fit++;
  if(t==56)out[2+num++]=i;
 }
 out[0]=fit;out[1]=num;
}
/* The only full-expression evaluation used in testing. */
static inline int paid(const int *a,const int *b,int k,const int *y,double *res) {
 int same=0,above=0;double err=0;
 for(int i=0;i<24;i++){
  int v=op(a[i],b[i],k),d=v-y[i];
  same+=!d;above+=d>0;err+=(double)abs(d)/(1+v+y[i]);
 }
 res[0]=same/24.;res[1]=err/24.;res[2]=above/24.;return same==24;
}
#define STEP 5
#define WIDTH 103
#define NF 56
typedef struct {int n;double mean[3],best[3],last[3],cur[3];} Memo;
static void add(Memo *m,const double *f,int finished){
 for(int i=0;i<3;i++)m->cur[i]+=f[i];
 if(!m->n || f[0]>m->best[0] || (f[0]==m->best[0] && f[1]<m->best[1]))memcpy(m->best,f,24);
 for(int i=0;i<3;i++)m->mean[i]+=f[i];
 m->n++;
 if(finished){
  for(int i=0;i<3;i++)m->last[i]=m->cur[i]/STEP;
  memset(m->cur,0,24);
 }
}
/* No joint per-row expression input here. The last ten columns are history only. */
static inline void state(double *v,const double *stat,int j,int n,const Memo *m,int show) {
 const double *p=stat+(j*WIDTH+n/STEP)*(NF-10);
 memcpy(v,p,sizeof(double)*(NF-10));
 double *w=v+NF-10;
 if(show && m->n){
  w[0]=1;
  for(int i=0;i<3;i++){w[1+i]=m->mean[i]/m->n;w[4+i]=m->best[i];w[7+i]=m->last[i];}
 }else memset(w,0,10*sizeof(double));
}
/* Tree nodes stored as [feature or -1,threshold,left,right,value]. */
static inline double bid(const double *v,const double *forest,int trees){
 double sum=0;
 for(int b=0;b<trees;b++){
  int j=(int)forest[b];const double *p=forest+trees+j*5;
  while(p[0]>=0){j=(int)(v[(int)p[0]]<=p[1]?p[2]:p[3]);p=forest+trees+j*5;}
  sum+=p[4];
 }
 return sum;
}
/* Training-only dense exposure. One queue per pass, always stop on first consistent. */
API int expose(const int *tab,const int *z,const int *y,const int *queues,const int *sizes,const double *stat,double *data,int *out,double *trace){
 int ix=0;
 for(int j=0;j<3;j++){
  Memo m={0};
  for(int n=0;n<sizes[j];n++){
   if(n%STEP==0){state(data+ix*NF,stat,j,n,&m,1);ix++;}
   int id=queues[j*512+n];const int *p=tab+3*id;
   double *t=trace+3*(512*j+n);
   int hit=paid(z+p[0]*24,z+p[1]*24,p[2],y,t);
   out[4*ix-4]=j;out[4*ix-3]=n/STEP;out[4*ix-2]=hit;out[4*ix-1]=n+1;
   if(hit)break;
   add(&m,t,n%STEP==4);
  }
 }
 return ix;
}
/* kind 0 N, 1 H, 2 R/W, 3 S/M, 4 A. Queue head is the only allowable probe. */
API int schedule(int kind,int limit,const int *tab,const int *z,const int *y,const int *queues,const int *sizes,const int *global,const double *stat,const int *w,const double *forest,int trees,int shadow,int *ids,double *res,int *actions,int *alt){
 int count[3]={0};Memo m[3]={0};double val[3]={0},blank[3]={0},v[NF];
 int chosen=-1,revise=1;
 for(int i=0;i<limit;i++){
  if(kind==0){chosen=global[i];}
  else if(kind<=2){
   chosen=-1;
   for(int j=2;j>=0;j--)if(count[j]<sizes[j] && (chosen==-1 || (kind==2 && count[j]*w[chosen]<count[chosen]*w[j])))chosen=j;
  }else if(revise){
   for(int j=0;j<3;j++)if(count[j]<sizes[j] && (i==0||j==chosen)){
    state(v,stat,j,count[j],m+j,kind==4); val[j]=bid(v,forest,trees);
    if(shadow){
     state(v,stat,j,count[j],m+j,0);blank[j]=bid(v,forest,trees);
    }
   }
   int r=-1;chosen=-1;
   for(int j=2;j>=0;j--)if(count[j]<sizes[j]){
    if(chosen==-1||val[j]>val[chosen])chosen=j;
    if(shadow && (r==-1||blank[j]>blank[r]))r=j;
   }
   if(shadow)alt[i]=r;
  }
  if(chosen<0||chosen>2||count[chosen]>=sizes[chosen])return -1000-i;
  int id=queues[chosen*512+count[chosen]++];
  ids[i]=id;actions[i]=chosen;
  const int *p=tab+3*id;
  if(paid(z+p[0]*24,z+p[1]*24,p[2],y,res+i*3))return i+1;
  revise=count[chosen]%STEP==0||count[chosen]==sizes[chosen];
  if(kind==4)add(m+chosen,res+i*3,revise);
 }
 return 0;
}
API int deep(int limit,const int *joins,const int *a,const int *b,const int *y,const int *ids,double *res){
 for(int i=0;i<limit;i++){
  int id=ids[i];const int *p=joins+2*(id/5);
  if(paid(a+p[0]*24,b+p[1]*24,id%5,y,res+i*3))return i+1;
 }
 return 0;
}
API int full(const int *tab,const int *z,const int *y){
 int hits=0;
 for(int j=0;j<26250;j++){
  const int *p=tab+3*j;double r[3];
  hits+=paid(z+24*p[0],z+24*p[1],p[2],y,r);
 }
 return hits;
}
