"""Link published raw and secondary-reader artifacts to the independently closed inventory.
This is a read-only referential integrity check, not another native replay.
"""
from pobase import *
def run():
 closed=read(X/'closed.json')
 assert closed==read(Q/'closed.json')and closed['state']=='CLOSED'
 inventory=read(resolve(closed['inventory'],Q))
 idx={k:(n,h)for k,n,h in inventory}
 assert len(idx)==len(inventory)==closed['files']
 assert sum(v[0]for v in idx.values())==closed['bytes']
 assert closed['identity']==fh(X/'identity.json') and closed['audit']==fh(X/'audit.json')
 accepted={};counts=defaultdict(Counter)
 def expect(k):
  n,h=idx[k]
  p=Q/k
  assert p.stat().st_size==n and fh(p)==h,k
  return read(p)
 def ref(k,b):
  name=k+'/'+b['path']
  assert (b['size'],b['hash'])==idx[name],name
  return name
 verified={r['tag']:r for r in csv.DictReader((X/'tables/reviews.csv').read_text('utf-8-sig').splitlines())}
 frozen={t['tag']for t in read(X/'protocol.json')['steps']}
 assert frozen<=verified.keys()
 for tag in sorted(verified):
  d='runs/'+tag;e='review/'+tag
  cfg=expect('plans/'+tag+'.json')
  job=expect(d+'/done.json');full=expect(e+'/done.json')
  meta=verified[tag];role=cfg['role'];report=counts[role]
  assert full['link']==job['hash']==idx[d+'/data.gz'][1]==meta['seedResults']
  assert meta['review']==idx[e+'/done.json'][1] and role==meta['role']
  assert (tag in frozen)==(role!='dev')
  for f in full['blocks']:ref(e,f)
  report['readerPieces']+=len(full['blocks'])
  report['groups']+=1
  rows=expect(d+'/data.gz');assert len(rows)==job['tickets']==int(meta['tickets'])
  for row in rows:
   report['assignedTickets']+=1
   arm=row['arm'];s=row['seed'];assert cfg['seeds'][row['id']]==s
   if 'artifact' not in row:
    assert not row['ok'];report['noRaw']+=1
    continue
   name=ref(d,row['artifact']);assert name==f'{d}/raw/{arm}/{s}.gz' and name not in accepted
   accepted[name]=role
   report['bound']+=1;report['bytes']+=idx[name][0]
   report['withUnresolved']+=int(not row['ok'])
 allraw={k for k in idx if k.startswith('runs/') and '/raw/'in k}
 other=sorted(allraw-accepted.keys())
 assert set(accepted)<=allraw and other and all(n.startswith('runs/contest/raw/')for n in other)
 assert len(accepted)==sum(x['bound']for x in counts.values())
 assert counts['confirmWorld']['noRaw']==6 and counts['confirmCombat']['withUnresolved']==1
 assert counts['confirmCombat']['noRaw']==0
 assert not any(s.endswith('.partial')for s in idx)
 answer=dict(frozen=len(frozen),reviewed=len(verified),registered=counts,allRaw=len(allraw),unpublished=other,
   rawBindingsDigest=sig(accepted),byJob=sum(x['assignedTickets']for x in counts.values()),checked=len(accepted),
   directory=fh(Q/'closed.json'))
 if ARC:assert read(X/'bindings.json')==answer
 else:put(X/'bindings.json',answer)
 print(now(),len(accepted),len(other),dict(counts))
if __name__=='__main__':run()
