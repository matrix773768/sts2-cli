"""Reconcile frozen assignments, admitted blocks and all release indexes without the producer."""
from foundation import *
def independent_history():
 import numpy as np
 import historical
 h=read(U/'historical.json');groups={k:load(r)for k,r in h['roles'].items()}
 src=read(V/'reservation.json')['roles']['training'][:11776]
 assert len(set(src))==len(src)==11776
 fit_ids=np.load(P/'tensors/fit-network.npz')['seeds']
 part=read(R/'docs/grm-bridge-diag-1/split.json')
 assert sig(fit_ids)==part['seedDigest']
 denied=set(int(fit_ids[i])for i in range(2048)if i in part['select']or part['inner'][i]==0)
 for p in [P/'split.gz',P/'preallocated.gz']:
  z=read(p)
  denied.update(v['seed']for role in ['development','discovery']for v in z[role])
 denied.update(s for a,b,pair in read(G/'sample.gz')for ix,s,t,m in pair)
 for root in [P,G]:
  for name,n,h0 in load(read(root/'closed.json')['inventory'],root):
   if not name.startswith('accepted/')or not name.endswith('.gz')or name.startswith('accepted/fitbranches/'):continue
   assert fh(root/name)==h0
   z=read(root/name)
   denied.update(v[0] for v in z['refs']if isinstance(v,list))
 assert src[:3584]==[r['ref'][0]for r in groups['development']]
 assert [i for i in src[3584:]if i not in denied]==[r['ref'][0]for r in groups['legacy']]
 assert [i for i in src[3584:]if i in denied]==[r['ref'][0]for r in groups['rejected']]
 data=sorted(sum(groups.values(),[]),key=lambda d:d['index']);assert sig(data)==h['order']
 table=[]
 for start in range(0,len(data),64):
  seg=data[start:start+64];z=read(V/seg[0]['block']);assert seg[0]['blockHash']==fh(V/seg[0]['block'])
  assert z['refs']==[i['ref']for i in seg]and z['index']==start
  assert [sig({k:v for k,v in q.items()if k!='reader_cpu'})for q in z['receipts']]==[i['original']for i in seg]
  row=dict(batch=start,source=seg[0]['block'],producer='BV8/L',purpose='training',n=len(seg),located=0,bytes=0,dev=0,conflict=0,training_pool=0,accepted=0,unique=0,unresolved=0)
  for item in seg:
   s,k,p,h1,n=item['ref'][:5]
   assert p==f'training/{s}-L.gz'and k=='L'and (V/p).stat().st_size==n
   if item['role']=='rejected':assert fh(V/p)==h1
   row['located']+=1;row['bytes']+=n;row['unique']+=1
   if item['role']=='development':row['dev']+=1
   elif item['role']=='rejected':row['conflict']+=1
   else:
    row['training_pool']+=1
    if item['status']=='ActionLimit':row['unresolved']+=1
    else:row['accepted']+=1
  table.append(row)
 return groups,table
def registry():
 import reserve
 old,files=reserve.manual();s=read(U/'streams.json')
 assert files==s['inputs']and len(old)==s['before']
 pool=load(s['pool'])
 assert sig(pool['worlds']['blindXL1'])==s['blindXL1']
 # Canon imports legacy modules with their own module search paths. Localise the change.
 saved=sys.path[:]
 try:
  reserve.verify(pool,old);assert len(old)==s['after']
  from od_ids import canon
  all_ids=set()
  for n in read(V/'reservation.json')['roles']['training'][:11776]:
   x=canon(n);assert {x['seed'],x['low32']}<=old
   assert all_ids.isdisjoint([x['seed'],x['low32']])
   all_ids.update([x['seed'],x['low32']])
  for role,group in pool['worlds'].items():
   for x in group:
    v={x['seed'],x['low32']};assert len(v)==2 and all_ids.isdisjoint(v)
    all_ids.update(v)
 finally:sys.path[:]=saved;temps()
 return {k:[a['seed']for a in v]for k,v in pool['worlds'].items()}
def reconcile(final=True):
 pools=registry();old,table=independent_history()
 status={};got={};pending=[];admissions=[];anchors=[];storage=set();qualified=0;issued=[];aliases={};current=[]
 for role in ['pilot','development','legacy','training']:
  source=pools[role]if role in pools else [r['ref'][0] for r in old[role]]
  count=0;last=None;positions=[];n_bad=0;root=None
  for p in sorted((U/'blocks'/role).glob('*.gz')):
   assert p.name==f'{count:06}.gz'
   b=read(p);refs=b['records'];path=U/f'issued/{role}/{count:06}.json';q=read(path)
   if root is None:root=last=b['root']
   assert root==b['root']==q['root']and last==b['parent']==q['parent']
   assert b['release']==fh(path)and b['offset']==q['offset']==count
   assert source[count:count+len(refs)]==q['seeds']==[d['seed']for d in refs]
   if role in ['training','legacy']:
    assert len(refs)==min(BATCH,TARGET-qualified,len(source)-count)
   else:assert len(refs)==min(BATCH,len(source)-count)
   before=len(positions)
   item=bind(p);last=item['hash'];anchors.append(item)
   for j,v in enumerate(refs):
    s=v['seed'];assert s not in storage;storage.add(s)
    if role in old:assert v['ref']==old[role][count+j]['ref']
    else:issued.append((s,role,v['ref'][2]))
    assert v['ok']==(v['status']in ('Death','Boss2Clear'))
    if v['ok']:
     assert v['read']['verification']=='FULL'and None not in v['y']
     assert v['part']['files']['inputs']['hash']not in aliases
     aliases[v['part']['files']['inputs']['hash']]=s
     positions.append([item['hash'],j])
     if role in ['training','legacy']:qualified+=1
    else:
     n_bad+=1
     pending.append(dict(role=role,index=count+j,source=v['ref'][2],digest=v['ref'][3],outcome=v['status'],known=v['y']))
   admissions.append(dict(role=role,offset=count,paths=len(refs),accepted=len(positions)-before,trainingTotal=qualified,root=root,parent=b['parent'],hash=last,path=item['path'],seconds=b['wall'],at=b['at']))
   count+=len(refs)
  if final:
   assert len(list((U/'issued'/role).glob('*.json')))==sum(v['role']==role for v in admissions)
   if role!='training':assert count==len(source)
  got[role]=positions;status[role]=dict(total=count,eligible=len(positions),unresolved=n_bad,tip=last)
 for s,role,p in issued:
  assert p in (f'{role}/{s}-L.gz',f'unresolved/{role}/{s}.json')
 if final:
  assert qualified==TARGET
  assert {p for _,_,p in issued}=={f.relative_to(U).as_posix()for folder in [U/'pilot',U/'training',U/'unresolved']for f in folder.rglob('*')if f.suffix in ('.gz','.json')}
  assert not set(pools['blindXL1']).intersection(storage)
  assert not any(p.exists()for p in [U/'blindXL1',U/'testing',U/'confirm'])
 legacy=got['legacy'];new=got['training']
 nested=[];tests={};known={r['hash']:r for r in anchors}
 for p in sorted((U/'snapshots').glob('*.gz')):
  snap=read(p);name=p.stem
  assert snap['identity']==fh(U/'identity.json') and snap['name']==name
  assert all(known[r['hash']]==r for r in snap['blocks'])
  items=[[snap['blocks'][i]['hash'],j]for i,j in snap['worlds']]
  if name.startswith('interim'):assert items==(legacy+new)[:int(name[7:])]
  elif name.startswith('n'):nested.append((int(name[1:]),items))
  else:assert items==got['training'if name=='fresh'else name]
  tests[name]=dict(bind(p),worlds=len(items))
 prev=[];old_hashes={j for j,k in legacy}
 for n,items in sorted(nested):
  assert items[:len(prev)]==prev and n==len(items)
  k=round(n*len(legacy)/TARGET+1e-8)
  assert [x for x in items if x[0]in old_hashes]==legacy[:k]
  assert [x for x in items if x[0]not in old_hashes]==new[:n-k]
  tests['n'+str(n)].update(legacy=k,fresh=n-k);prev=items
 if final:
  assert len(nested)==5 and sorted(n for n,_ in nested)==list(CUTS)
  assert len(tests)==13
 return dict(roles=status,processed=qualified,denied=len(old['rejected']),distinct=len(storage),blindCommitment=read(U/'streams.json')['blindXL1'],snapshots=tests,attempts=pending),table,admissions
if __name__=='__main__':
 result,table,ad=reconcile(sys.argv[-1]=='final')
 print(now(),result['processed'],len(table),len(ad),result['roles'])
