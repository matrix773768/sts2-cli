"""Seal all public predictions together. No conditional battles until this step has passed."""
from db import *
from dphysical import root,play_all
from dmodel import inference
from brfeatures import battle
def check():
 lock('holdout');spec=lock('admit')
 assert len(spec['items'])==480
 for i,(a,b) in enumerate(zip(lock('plan')['items'],spec['items'],strict=True)):
  assert bind(U/a['path'])==a and unbind(b)['plan']==a
 return spec
def predict():
 spec=check();model=lock('models');rows=[];t=time.monotonic()
 units=lock('allocated')['rows']
 for k,n in [('menu',352),('growth',128)]:
  for start in range(0,n,32):
   p=U/f'predictions/{k}/{start:04d}.gz';batch=units[start+(0 if k=='menu'else 352):min(start+32,n)+(0 if k=='menu'else 352)]
   slots=[];v=[];c=[]
   for s in batch:
    i=s['index'];assert s['section']==k
    q=read(root(k,i,'tasks'))
    if q['groups']:
     slots.append(i);v.append(q['summary']['view'])
     # Growth uses the branch and unconditioned growth outputs only.
     c.append([battle(t)for t in q['groups'][0]['targets']]if k=='menu'else np.zeros((4,32),'f'))
   if not p.exists():
    out=inference(v,np.array(c),model)if v else {}
    put(p,dict(slots=slots,views=sig(v),conditions=sig(np.asarray(c)),arms=out,plan=fh(X/'plan.json')))
   a=read(p);assert a['slots']==slots and a['views']==sig(v) and a['conditions']==sig(np.asarray(c))
   if slots:assert len(a['arms'])==len(model['libs'])+5
   rows.append(dict(k=k,begin=start,ref=bind(p),n=len(slots)))
   update('predict-'+k,min(start+32,n),n,t)
 tag('predictions',dict(at=now(),batches=rows,admit=fh(X/'admit.json'),models=fh(X/'models.json'),holdout=fh(X/'holdout.json'),requests=spec['n']))
 print(now(),sum(x['n']for x in rows))
def sealed():
 check();s=lock('predictions')
 assert s['admit']==fh(X/'admit.json')and s['models']==fh(X/'models.json')and s['holdout']==fh(X/'holdout.json')
 for a in s['batches']:assert bind(U/a['ref']['path'])==a['ref']
 return s
if __name__=='__main__':
 with job():
  k=sys.argv[1]
  if k=='predict':predict()
  else:
   sealed();assert k in ('menu','growth');n=352 if k=='menu'else 128
   play_all(k,n,int(sys.argv[2]),32 if k=='menu'else 24)
