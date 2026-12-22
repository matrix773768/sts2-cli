"""Local native intervention replication and independent feature coverage."""
from db import *
import dfeature as ft,brmath,dhuman as hh
from dgroup import corr
def local():
 from dlocal import helper
 f=helper();summary=[];receipts=[];calls=0;seen=set()
 for j in range(64):
  d=read(U/f'local/independent/{j:04d}.gz')
  a=read(U/f'tasks/menu/{j:05d}.gz')
  q=d['request'];assert [q['seed'],q['key']]==pair('strength',8+j)
  assert q['origin']==a['summary']['source']['seed'] and q['hp']=='actual'
  assert q['key']not in seen;seen.add(q['key']);assert all(t['key'][1]!=q['key']for t in a['groups'][0]['targets'])
  for z in d['actions']:
   if z['reason']:continue
   after=[]
   for b in (True,False):
    before,post=f(dict(combat=q,plus=b,actions=[z['choice']]))
    assert post==z['frames'][int(b)]and before==(d['plus'][0]if b else d['base'])
    assert before['legal'][z['choice']]==z['action'] and before['board']['hand'][z['hand']]['kind']==z['card']
    after.append(sum(max(0,e['hp']) for e in post['board']['enemies']));calls+=1
   assert after[1]-after[0]==z['delta']
   receipts.append(dict(index=j,world=q['origin'],key=q['key'],req=sig(q),action=z['choice'],paired=sig(z['frames']),value=z['delta']))
 counter=Counter(r['value']for r in receipts)
 tag('response',dict(instances=len(receipts),replayed=calls,worlds=len(seen),counts=counter,groupMean=np.mean([float(r['mean'])for r in readtab('strength-support-independent')if r['mean']]),attackMean=np.mean([r['value']for r in receipts]),digest=sig(receipts)))
 tab('intervention',receipts);print(lock('response'))
def coverage():
 lock('predictions')
 z,ps=ft.dictionary();names=ft.labels(ps)+hh.NAMES[8:]
 v=[];cohort=[];ng=Counter()
 for r in readtab('roster'):
  k=r['k'];slot=int(r['idx'])
  if not r['reason']:
   w=read(U/f'tasks/{k}/{slot:05d}.gz')['summary']['view'];v.append(w);cohort.append(k)
   for s in w['states']:
    ng[k+'cards']+=len(s['deck']);ng[k+'negative']+=sum(c['cost']<0 for c in s['deck'])
    ng[k+'absent']+=int(not any(c['card_type']=='Power'for c in s['deck']))
 main=[];rep=[];mask=[];cost=[]
 for i in range(0,len(v),48):
  a,b,c=ft.block(v[i:i+48],ps);y,w,_=ft.block(v[i:i+48],ps,'repeat')
  main.append(np.concatenate([a[:,:3,:,2],b[:,:3,:,2]],2))
  rep.append(np.concatenate([y[:,:3,:,2],w[:,:3,:,2]],2))
  mask.append(np.c_[np.isnan(a).mean((1,3)),np.isnan(b).mean((1,3))]);cost.append(c)
 x=np.concatenate(main);y=np.concatenate(rep);m=np.concatenate(mask);obs=np.sum(cost,axis=0)/len(v)
 detail=[];brief=[]
 for k in ['menu','growth']:
  ix=np.array(cohort)==k
  for j,s in enumerate(names):
   v0=x[ix,:,j];v1=y[ix,:,j]
   detail.append(dict(cohort=k,id=s,coverage=np.isfinite(v0).mean(),missing=m[ix,j].mean(),changes=(abs(v0)>1e-8).mean(),retest=corr(v0,v1),disagreement=np.nanmean(abs(v0-v1))if np.isfinite(v0+v1).any() else None,ns=obs[j]if j<len(obs)else None))
  for name,ids in ft.groups().items():
   if name.startswith('X'):continue
   sub=x[ix][...,[names.index(p)for p in ids]].reshape(-1,len(ids))
   q=np.nan_to_num(sub).astype(float);q-=q.mean(0);q/=np.linalg.norm(q,axis=0).clip(1e-10)
   u=np.linalg.eigvalsh(q.T@q).clip(0);u/=u.sum();non=u[u>1e-10]
   brief.append(dict(cohort=k,model=name,n=ix.sum(),pc1=u.max(),effective=np.exp(-np.sum(non*np.log(non))),exposure=(abs(sub)>1e-8).mean(),missing=np.isnan(sub).mean()))
 tab('deployment-features',detail);tab('exposure',brief);put(X/'inventory-reference.json',ng);print(ng)
if __name__=='__main__':
 with job():local();coverage()
