"""Ancestry exclusions are computed on assignments, never on scores or end results."""
from foundation import *
def inventory(root):
 z=load(read(root/'closed.json')['inventory'],root)
 return {n:[s,h]for n,s,h in z}
def history():
 import numpy as np
 pin=read(V/'closed.json')
 assert pin['pin']==fh(R/'configs/rep-outer-official.json')and pin['inventory']==fh(V/'inventory.json.gz')
 inv=read(V/'inventory.json.gz')['files']
 parent=R/'docs/grm-bridge-1'
 pop=load(read(parent/'history.json')['old'],P)['pool']
 train=read(V/'reservation.json')['roles']['training']
 assert len(pop)==11776 and [x['seed']for x in pop]==train[:len(pop)]
 positions={r['seed']:i for i,r in enumerate(pop)};assert len(positions)==len(pop)
 tags=defaultdict(set);usage=defaultdict(set)
 def exclude(seed,name):
  if seed in positions:tags[seed].add(name)
 for s in train[:3584]:exclude(s,'R2.dev')
 for split in ['allocation','spares']:
  z=load(read(parent/(split+'.json'))['pool'],P)
  for k,v in z.items():
   for r in v:
    if r['parent']!='V':continue
    s=r['seed'];assert r['source']==pop[positions[s]]['source']
    usage[s].add('BRIDGE.'+split+'.'+k)
    if k!='fit':exclude(s,'BRIDGE.'+k)
 for f in ['pilot','donor']:
  for r in read(L/f'bv-diag-1/main/refs/{f}-training.gz'):
   assert positions[r['seed']]<3584 and pop[positions[r['seed']]]['source']==r['hash']
   exclude(r['seed'],'BV-DIAG.'+f)
 for root in (P,G):
  rep=inventory(root)
  for path,(size,h) in rep.items():
   if not(path.startswith('accepted/')and path.endswith('.gz')):continue
   p=root/path;assert fh(p)==h
   k=path.split('/')[1]
   for ref in read(p)['refs']:
    if not ref or type(ref)!=list:continue
    s=ref[0]
    if s not in positions:continue
    usage[s].add(root.parent.name+'.'+k)
    if root==G or k!='fitbranches':exclude(s,root.parent.name+'.'+k)
 assert rep['sample.gz'][1]==fh(G/'sample.gz')
 for a,b,rows in read(G/'sample.gz'):
  for i,s,*_ in rows:
   assert positions[s]==i;exclude(s,'R2.sensitivity')
 spr=read(R/'docs/grm-bridge-diag-1/split.json')
 arr=np.load(P/'tensors/fit-network.npz')['seeds']
 assert sig(arr)==spr['seedDigest'],(sig(arr),spr['seedDigest'])
 for i,value in enumerate(arr[:2048]):
  s=int(value)
  if i in spr['select']:exclude(s,'BD.program_selection')
  if spr['inner'][i]==0:exclude(s,'BD.early_stop')
 by={'development':[],'legacy':[],'rejected':[]}
 sources=[];aliases=set()
 for j in range(0,len(pop),64):
  chunk=f'blocks/training/{j:05}.gz'
  assert fh(V/chunk)==inv[chunk][1]
  block=read(V/chunk)
  assert block['phase']=='training'and block['index']==j and len(block['refs'])==64
  for i,(ref,proof)in enumerate(zip(block['refs'],block['receipts'],strict=True),j):
   s,arm,path,h,size=ref[:5]
   assert s==pop[i]['seed']==proof['seed'] and path==pop[i]['path']==proof['path']and arm==proof['arm']=='L'
   assert [size,h]==inv[path] and h==pop[i]['source']==proof['hash']
   role='development'if i<3584 else 'rejected'if tags[s]else'legacy'
   row=dict(index=i,ref=ref,block=chunk,blockHash=inv[chunk][1],original=sig({k:v for k,v in proof.items()if k!='reader_cpu'}),status=proof['status'],role=role,exclude=sorted(tags[s]),use=sorted(usage[s]))
   sources.append(row);by[role].append(row)
 return by,sources
def run():
 by,sources=history()
 from od_ids import canon
 old=set();new=set()
 for v in load(read(U/'streams.json')['pool'])['worlds'].values():
  for x in v:new.update([x['seed'],x['low32']])
 for row in sources:
  c=canon(row['ref'][0]);pair={c['seed'],c['low32']}
  assert len(pair)==2 and not pair.intersection(old)and not pair.intersection(new)
  old.update(pair)
 for k,v in by.items():
  print(k,len(v),Counter(x['status']for x in v),sum(x['ref'][4]for x in v),now())
  put(U/f'queue/{k}.gz',v)
 put(U/'historical.json',dict(admission=fh(U/'streams.json'),code=fh(HERE/'historical.py'),order=sig(sources),roles={k:bind(U/f'queue/{k}.gz')for k in by},group={k:len(v)for k,v in by.items()},exclude=Counter(t for r in sources for t in r['exclude'])))
if __name__=='__main__':print({k:len(v)for k,v in history()[0].items()})
