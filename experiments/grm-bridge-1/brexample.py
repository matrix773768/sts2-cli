"""Pilot before learning. Score only one sampled real menu, then return to Official."""
from brbase import *
from brpanel import public,source,query
from brmath import measure
from brforge import bank
def demo(a,t,cache=True):
 q=query(a,t);v=public(q);programs=bank(18,'demo')
 z,stats=measure(v,programs,'pilot-demo',cache)
 coef=rng('demo-linear').normal(size=len(z))
 vals=np.stack([r['values']for r in z])
 ok=np.isfinite(vals[:,:,2]).all(axis=1)
 y=coef[ok]@np.tanh(vals[ok,:,2])
 return dict(view=v,programs=programs,evidence=z,stats=stats,scores=y.tolist(),used=ok.tolist(),weights=coef.tolist(),choice=int(np.argmax(y)),hash=sig(q))
def main():
 import bv,brplay
 r=read(U/'design/pilot.gz')[0];s=r['seed'];t=r['step']
 pre=demo(source(r),t)
 put(U/'demo/prior.gz',pre)
 brplay.produce('demoplay',[['demoplay',s,'L',[t,pre['choice'],pre['hash']]]],workers=1,readers=1)
 ref,d=next(brplay.result('demoplay'))
 a=read(U/ref[2]);cold=demo(a,t,False)
 assert pre['hash']==cold['hash']and np.allclose(cold['scores'],pre['scores'],rtol=0,atol=1e-12)and pre['choice']==a['world']['tape'][t]
 for x,y in zip(pre['evidence'],cold['evidence']):
  for k in ('values','se','n'):np.testing.assert_equal(x[k],y[k])
 put(X/'first.json',dict(ref=ref,receipt=d,root=r,chosen=pre['choice'],scores=pre['scores'],prior=bind(U/'demo/prior.gz'),recomputed=True))
 table=[]
 for i,(p,item)in enumerate(zip(pre['programs'],pre['evidence'])):
  for j,post in enumerate(pre['view']['states']):
   e=item['values'][j]
   table.append(dict(choice=j,card=post['deck'][-1]['kind']if j<3 else'SKIP',selected=j==pre['choice'],score=pre['scores'][j],expr=raw(p['expr']).decode(),before=e[0],after=e[1],minusSkip=e[2],use=e[3],depend=e[4],G=e[5],deltaSE=item['se'][j,2],samples=item['n'][j,2],nsAllOptions=item['ns'],useForScore=pre['used'][i]))
 tab('first',table);print(s,t,r['base'],pre['choice'],pre['scores'],d['status'])
if __name__=='__main__':
 with job():main()
