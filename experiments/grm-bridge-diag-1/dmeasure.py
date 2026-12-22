"""Read raw FULL proofs, preflight commitments and second reader receipts without the fitter."""
from db import *
def reassemble_plan(k,i):
 pr=read(U/f'proof/{k}/{i:05d}.gz');p=U/f'tasks/{k}/{i:05d}.gz'
 f=U/f'fights/{k}/{i:05d}.gz';assert bind(f)==pr['ref']and fh(p)==pr['plan']
 d=read(p);track=read(f)
 assert track['plan']==pr['plan']and len(track['rows'])==len(pr['receipts'])==pr['total']
 obs={};all0=set();mask=Counter()
 for r,entry in zip(track['rows'],pr['receipts']):
  g,j=r['g'],r['k'];group=d['groups'][g];t=group['targets'][j]
  assert r['proof']=='FULL'and len(r['actual'])==len(r['proofs'])==64
  for ty in 'bc':assert r['counts'].get(ty+'_passed',0)==r['counts'].get(ty+'_submitted',0)
  assert [r['req'],r['boundary']]==entry[:2]
  win,end,spent=entry[2];assert win==(end>0)and end==r['end']and win==r['win']and spent==r['spent']
  for name in r['n']:
   assert (g,j,name)not in obs
   target,=[a for a in group['styles']if a['name']==name]
   prefix=target['base'];it=prefix['rp6']['items']
   assert prefix['origin']==d['summary']['source']['seed']and it[0]['step']==len(prefix['prefix'])
   seed0,key0=t['key']
   query=dict(**prefix,bv8=True,act2_standard=it[0]['act']==2,seed=seed0,key=key0,enc=t['enc'],hp=t['hp'])
   assert sig(query)==r['req']
   loss=target['state']['hp'if t['hp']=='actual'else'max']-end
   assert r['net']==loss
   blocked=t['hp']=='full'and spent>0
   assert bool(r['mask'])==blocked
   obs[g,j,name]=None if blocked else (loss,int(not win))
   mask[r['mask']]+=1
   all0.add(tuple(t['key']))
 assert len(obs)==sum(len(g['targets'])*len(g['styles'])for g in d['groups'])
 return d,obs,len(track['rows']),all0,mask

def measure():
 lock('holdout');pred=lock('predictions');ad=lock('admit');keys=set();audit=[];cases=[];allrows=[];ct=Counter()
 for row,ref in zip(lock('allocated')['rows'],ad['items'],strict=True):
  k=row['section'];i=row['index'];plan,obs,num,ids,mask=reassemble_plan(k,i)
  assert keys.isdisjoint(ids);keys.update(ids);s=plan['summary']['source'];assert s['seed']==row['seed']
  raw0=read(U/f'fights/{k}/{i:05d}.gz');check=unbind(ref)
  assert check['plan']['hash']==raw0['plan']
  for a,b in zip(check['receipts'],raw0['rows'],strict=True):
   assert a[:3]==[b['req'],b['initial'],b['board']]
   assert b['proof']=='FULL'
   ct.update(b['counts'])
  reason=plan.get('blocked','')
  if reason:cases.append(dict(role=k,i=i,seed=s['seed'],reason=reason))
  labels=[]
  for (g,j,name),v in sorted(obs.items()):
   z=plan['groups'][g]['targets'][j];labels.append([g,j,name,v])
   if v is None:cases.append(dict(role=k,i=i,seed=s['seed'],g=g,j=j,action=name,reason='generated_active',enc=z['enc']))
  audit.append(dict(role=k,i=i,seed=s['seed'],logical=len(obs),keys=len(ids),physical=num,valid=mask[''],death=sum(v[1]for v in obs.values()if v),negative=sum(v[0]<0 for v in obs.values()if v),excluded=mask['generated_active'],reason=reason,hash=fh(U/f'proof/{k}/{i:05d}.gz'),cpu=raw0['cpu']/1e9))
  allrows.append(dict(k=k,i=i,seed=s['seed'],base=s.get('base'),take=s.get('take'),distinct=s.get('distinct'),labels=labels,targets=[g['targets']for g in plan['groups']]))
 assert sum(x['logical']for x in audit)==pred['requests']
 p=U/'verified.gz';put(p,allrows);tab('receipts',audit);tab('exceptions',cases or [dict(reason='none')])
 tag('measured',dict(at=now(),data=bind(p),counts=ct,keys=len(keys),logical=pred['requests'],physical=sum(x['physical']for x in audit),pred=fh(X/'predictions.json')))
 print(lock('measured'))
if __name__=='__main__':
 with job():measure()
