"""Policy proposals. All thresholds and tuning here are development choices, not inference."""
from base2 import *
from arena2 import index
def tables(models,groups,minfreq=0):
 z={}
 for tag in groups:
  m=models[tag]
  for k,n in m['support'].items():
   if k.startswith('C:')and n>=minfreq:z[k[2:]]={}
 for k,d in z.items():
  for tag in groups:
   m=models[tag];w=m['weights']
   d[tag]=dict(main=w.get('C:'+k,0.),dup=.56*w.get('D:'+k,0.),up=.53*w.get('U:'+k,0.),**{b[5:]:.55*w.get('T:'+b[5:]+':'+k,0.)for b in w if b.startswith('boss:')})
 return z
def plan(margin,weights,raw=0,take=0,repeat=1,enemy=1,pair=0):
 return dict(margin=margin,weights=weights,raw=raw,take=take,repeat=repeat,enemy=enemy,pair=pair)
def design(k):
 if k=='harness':
  # Engineering only. L-only estimates, wide override region, all code paths.
  dat=read(U/'earlyfit.json')
  return dict(transition=plan(.04,{'2':1},enemy=0),**{'1':plan(.025,{'1':.45},.4),'2':plan(.03,{'2':1},.2)}),tables(dat,('1','2'),50)
 if k=='expose':return {'2':dict(expose=True)},{}
 if k in ('rare','plain','blend','lean','hinge'):
  models=read(X/'boss-model.json')['groups'];w=tables(models,('mix1','mix2'),90)
  plans={}
  if k!='plain':plans['transition']=plan(.125,{'mix2':1.},repeat=.6,enemy=0.)
  if k!='rare':plans['2']=plan(.045,{'mix2':1.},raw=.72,take=.028,repeat=.8,enemy=.85)
  if k in ('blend','lean'):plans['1']=plan(.04,{'mix1':.22,'mix2':.63},raw=.83,take=.012,repeat=.65,enemy=.8)
  if k=='lean':
   for v in plans.values():v['enemy']=v['repeat']=0
  return plans,w
 raise ValueError(k)
def propose(k,pool,start,n,reuse,name=None):
 a,x=design(k);name=name or k
 index(name,pool,start,n,'R',rule='adjust',acts=[1,2],plans=a,coefficients=x,reuse=bool(reuse),origin=k)
if __name__=='__main__':
 with job():
  k,p,i,n,reuse,*opts=sys.argv[1:]
  propose(k,p,int(i),int(n),int(reuse),*opts)
