// Scalar enumerator with exact integer arithmetic and bitsets for simultaneous operator assignments.
// No data files opened. Stdin is an anonymous evidence stream; stdout contains only matches and work.
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <vector>
#include <cassert>
using namespace std;
using mask=uint64_t;
constexpr int B=21;
struct Form{int k;int edges[3][3];};
struct Point{
 int n,g,f,want;
 int rows[7][B];
 bool filter[7];
 mask allow[2][4];
};
int op(int j,int a,int b){return j==0?a+b:j==1?a*b:max(a-b,0);}
long long tested=0,seen=0,physical=0,steps=0,matched=0;
inline mask accept(const Point&q,const Form &v,const array<int,4>&slot){
 int hi[2]={-1,-1},lo[2]={1000000000,1000000000},sum[2]={0,0};
 ++seen; physical+=q.n;steps+=q.n*(v.k-1);
 for(int h=0;h<q.n;h++){
   const int* r=q.rows[h];int z[7]={r[slot[0]],r[slot[1]],r[slot[2]],r[slot[3]],0,0,0};
   for(int p=0;p<v.k-1;p++){
      const int* e=v.edges[p];z[4+p]=op(e[0],z[e[1]],z[e[2]]);
   }
   const int y=v.k==1?z[0]:z[2+v.k];
   for(int g=0;g<=q.filter[h];g++){
     hi[g]=max(hi[g],y);lo[g]=min(lo[g],y);sum[g]+=y;
   }
 }
 mask out=0;
 for(int g=0;g<=1;g++){
   if(hi[g]<0){if(q.want==-2147483647-1)for(int f=0;f<4;f++)out|=q.allow[g][f];continue;}
   if(hi[g]==q.want)out|=q.allow[g][0];
   if(lo[g]==q.want)out|=q.allow[g][1];
   if(sum[g]==q.want)out|=q.allow[g][2];
   if(hi[g]-lo[g]==q.want)out|=q.allow[g][3];
 }
 return out;
}
int main(){
 int forms,properties,alternatives;
 assert(scanf("%d%d%d",&forms,&properties,&alternatives)==3 && alternatives==48);
 vector<Form> all(forms);
 for(auto& r:all){
    assert(scanf("%d",&r.k)==1&&r.k>=1&&r.k<=4);
    for(int i=0;i<r.k-1;i++)for(int j=0;j<3;j++){
        int &v=r.edges[i][j];assert(scanf("%d",&v)==1 && v>=0 && v<(j==0?3:4+i));
    }
 }
 vector<vector<array<int,4>>> subsets(5);
 for(int i=0;i<B;i++){
    subsets[1].push_back({i,0,0,0});
    for(int j=i+1;j<B;j++){
      subsets[2].push_back({i,j,0,0});
      for(int k=j+1;k<B;k++){
        subsets[3].push_back({i,j,k,0});
        for(int l=k+1;l<B;l++)subsets[4].push_back({i,j,k,l});
      }
    }
 }
 for(int w=0;w<properties;w++){
   int id,n;assert(scanf("%d%d",&id,&n)==2 && n>=1);
   vector<Point> examples(n);
   for(auto &p:examples){
      assert(scanf("%d%d",&p.n,&p.want)==2&&p.n>=1&&p.n<=7);
      for(int i=0;i<p.n;i++){
         int v;assert(scanf("%d",&v)==1&&(v==0||v==1));p.filter[i]=(v!=0);
         for(int j=0;j<B;j++)assert(scanf("%d",&p.rows[i][j])==1&&p.rows[i][j]>=0&&p.rows[i][j]<=64);
      }
      for(int g=0;g<2;g++)for(int k=0;k<4;k++){
        unsigned long long u;assert(scanf("%llu",&u)==1);p.allow[g][k]=u;
      }
   }
   for(int i=0;i<forms;i++){
      auto &v=all[i];
      for(auto &subset:subsets[v.k]){
        mask active=(1ULL<<alternatives)-1;++tested;
        for(auto &q:examples){
           active&=accept(q,v,subset);if(!active)break;
        }
        if(active){
           matched++;
           printf("%d %d %d %d %d %d %llu\n",id,i,subset[0],subset[1],subset[2],subset[3],(unsigned long long)active);
        }
      }
   }
 }
 fprintf(stderr,"%lld %lld %lld %lld %lld\n",tested,seen,physical,steps,matched);
}
