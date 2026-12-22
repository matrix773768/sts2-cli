"""Second parent readback against raw four-action FULL records and cross-era IDs."""
from db import *
import brattest,brids
def main():
 seen,chain,eng=brids.union();s=lock('streams')
 assert s['chain']==chain and s['engines']==eng
 for a in old.registry()['worlds'].values():
  for r in a:seen.update([r['seed'],r['low32']])
 for a in old.registry()['keys'].values():
  for i,k,l in a:seen.update([i,l,k%2**32])
 assert len(seen)==s['before']
 from od_ids import canon
 for a in registry()['keys'].values():
  for i,k,l in a:
   assert l==canon(i)['low32'] and seen.isdisjoint([i,l,k%2**32]);seen.update([i,l,k%2**32])
 assert len(seen)==s['after'];del seen
 h={r['seed']:r for r in readtab('parents')if r['section']!='growth'}
 rows=[];t=time.monotonic()
 for k in ['fit','discovery','spare','development']:
  y=read(P/f'data/{k}.json')
  ok=Counter();used=set();ledger=brattest.ledger(k+'branches')
  with ProcessPoolExecutor(2)as pp:
   for r in pp.map(brattest.branch_one,[f'data/{k}/{i:05d}.gz'for i in range(y['rows'])],chunksize=8):
    if r is None:continue
    st=h.pop(str(r['world']));assert st['prefix']==r['prefix']and st['section']==('discovery' if k=='spare'else k)
    for path,hash0 in r['refs']:
     if path in ledger:assert ledger[path]['hash']==hash0;used.add(path)
    ok['roots']+=1;ok['actions']+=r['observed'];ok['events']+=r['events']
  assert used==set(ledger)
  rows.append(dict(part=k,**ok,verified=len(ledger)))
  print(k,ok,time.monotonic()-t)
 assert not h
 tab('source_audit',rows)
if __name__=='__main__':
 with job():main()
