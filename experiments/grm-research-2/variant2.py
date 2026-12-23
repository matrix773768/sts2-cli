"""Frozen developmental policies. Combined old and recent evidence, no target-specific manual bonuses."""
from decide2 import *
from slope2 import coeffs
from shadow2 import compare
def material(full=True):
 fit=coeffs('pool','target')
 local=read(X/'boss-model.json')['groups']
 z=tables(dict(mix1=local['mix1'],total=dict(weights=fit['weights'],support=fit['support'])),('mix1','total'),120)
 return z
def build(k):
 if k=='identity':return design('expose')
 if k=='none':return {},{}
 w=material()
 one=plan(.04,{'mix1':.22,'total':.63},raw=.83,take=.012,repeat=.65,enemy=.8)
 two=plan(.045,{'total':1.},raw=.72,take=.028,repeat=.8,enemy=.85)
 ret={'1':one,'2':two}
 if k=='stable':return ret,w
 if k=='card':
  for p in ret.values():p.update(repeat=0.,enemy=0.)
 elif k=='late':ret.pop('1')
 elif k=='early':ret.pop('2')
 elif k=='force':
  ret['1']=plan(.024,{'mix1':.31,'total':.88},raw=.55,take=.0,repeat=1,enemy=1)
  ret['2']=plan(.03,{'total':1.},raw=.3,take=.02,repeat=1,enemy=1)
 else:raise ValueError(k)
 return ret,w
def register(name,k,pool,start,n,reuse):
 a,x=build(k)
 index(name,pool,start,n,'R',rule='adjust',acts=[1,2],plans=a,coefficients=x,reuse=bool(reuse),origin=k)
def setup():
 tab('variants',compare(1024,{k:build(k)for k in ['stable','card','force']}))
 register('stable','stable','hist',0,2048,0)
 register('card','card','hist',0,2048,0)
if __name__=='__main__':
 with job():
  if len(sys.argv)==1:setup()
  else:
   name,k,p,i,n,u=sys.argv[1:];register(name,k,p,int(i),int(n),int(u))
