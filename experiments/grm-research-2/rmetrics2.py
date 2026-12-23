"""Read raw FULL proofs, preflight commitments and second reader receipts without the fitter."""
from base2 import *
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


# Raw request reassembly above adapted from BRIDGE-DIAG-1 dmeasure.py.
def stat(rows):
 out=[]
 for target in ('StampedeCard','Tremble'):
  v=[u for u in rows if u['card']==target]
  blocks=[]
  for p,q in zip(v[::2],v[1::2],strict=True):
   assert p['pair']==q['pair']and p['copies']==0<q['copies']
   if p['excluded']or q['excluded']:continue
   score=lambda z:(z['T']-z['A'])/4
   gap=score(p)-score(q);s=int(p['rank']>q['rank'])-int(p['rank']<q['rank'])
   formal=(p['chosen']*score(p)+q['chosen']*score(q))
   blocks.append(dict(first=score(p),repeat=score(q),contrast=gap,quota=s*gap/4,rule_minus_formal=(score(p)-formal)/2,half1=p['odd']-q['odd'],half2=p['even']-q['even']))
  g=np.array([[r['half1'],r['half2']]for r in blocks]);corr=np.corrcoef(g.T)[0,1]
  for measure in blocks[0]:
   if measure.startswith('half'):continue
   x=np.array([r[measure]for r in blocks])
   u,n=np.unique(x,return_counts=True);bs=rng('cond',target,measure).multinomial(len(x),n/n.sum(),30000)@u/len(x)
   l,h=np.quantile(bs,[.025,.975])
   out.append(dict(card=target,measure=measure,assigned=len(v)//2,known=len(x),avg=x.mean(),lower=l,upper=h,splits=corr))
   print(target,measure,len(x),x.mean(),l,h,corr)
 tab('conditional',out)
def review():
 from rproof2 import root
 from random2 import K
 a=lock('random-admit');c=lock('random-check');data=unbind(c['data'])
 rows=[];seen=set();cost=Counter();details=[]
 for i,r in enumerate(data):
  if i%48==0:guard()
  u=unbind(a['admit'][i])
  d,obs,n,used,m=reassemble_plan(K,i)
  assert d['summary']['source']==r and u['file']==bind(root(K,i,'tasks'))
  assert r['keys']==[pair('dev',4*i+j)for j in range(4)]
  assert seen.isdisjoint(used);seen.update(used)
  p=read(root(K,i));b=read(root(K,i,'proof'))
  cost.update(fights=n,b=b['counts'].get('b',0),c=b['counts'].get('c',0),cpu=p['cpu'])
  row=dict(pair=r['seq'],seed=r['seed'],step=r['step'],card=r['name'],copies=r['copy'],chosen=int(r['pick']==r['t']),rank=r['gap'],excluded=u.get('exclude')or'',input=fh(root(K,i,'tasks')),file=b['ref']['hash'])
  if n:
   assert n==8 and len(used)==4 and not row['excluded']
   for y,z in zip(p['rows'],u['receipts'],strict=True):
    assert z[:3]==[y['req'],y['initial'],y['board']]and y['opening']==z[4]
    cost['potion_count']+=y['spent'];cost['deaths']+=int(not y['win']);cost['change_at_entry']+=int(y['opening']!=y['hp'])
    details.append(dict(seed=r['seed'],key_index=y['k'],option=y['n'][0],boss=d['summary']['view']['pre']['boss'],win=int(y['win']),hp=y['hp'],opening=y['opening'],end=y['end'],spent=y['spent'],hash=y['req']))
   xx=np.array([[obs[0,j,k][1]for k in ['t','a']]for j in range(4)])
   cost['both_dead']+=int((xx.sum(1)==2).sum());cost['same_net']+=sum(obs[0,j,'t'][0]==obs[0,j,'a'][0]for j in range(4))
   d0=xx[:,1]-xx[:,0];row.update(T=4-xx[:,0].sum(),A=4-xx[:,1].sum(),odd=d0[::2].mean(),even=d0[1::2].mean())
  rows.append(row)
 assert len(seen)*2==len(details)==cost['fights']==a['total']
 tab('conditional-worlds',rows);tab('conditional-keys',details);stat(rows)
 put(X/'audit-conditional.json',dict(cost=cost,n=len(rows),keys=len(seen),digest=sig(rows),shots=sig(details)))
 print(cost)
if __name__=='__main__':
 with job():review()
