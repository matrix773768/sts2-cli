"""Read-only check of compact results against the original two readers and the single-battle proofs.
Use recount2.py --heavy separately for byte checks on every native payload, including unselected trials.
"""
from recount2 import *
def lightweight():
 for f in docs.glob('*.sha256'):
  if f.name.endswith('.zip.sha256'):continue
  digest,k=f.read_text('utf8').split()
  assert k==f.stem+'.json' and sha(docs/k)==digest
  for path,h in read(docs/k).get('files',{}).items():
   p=(here if path.endswith(('.py','.rs'))else docs)/path
   assert sha(p)==h,p
 closed=read(docs/'closed.json')
 for k,v in [('confirmation','confirm'),('audit','audit-confirm'),('streams','streams'),('ledger','cost'),('scores','confirm-summary')]:
  assert sha(docs/(v+'.json'))==closed[k]
 assert closed['status']=='GRM_RESEARCH_2_COMPLETE_FROZEN'and closed['stopped']
 assert closed['elapsed']<36000
 jobs=[json.loads(z)for z in (docs/'jobs.jsonl').read_bytes().splitlines()]
 opening=Counter((r['job'],r['start']['pid'])for r in jobs if 'start'in r)
 closing=Counter((r['job'],r['end']['pid'])for r in jobs if 'end'in r)
 assert opening==closing and sum(opening.values())==closed['jobs']
 summary=read(docs/'audit-mirror.json')
 assert summary['program']==sha(here/'mirror2.py')and summary['review']==closed['audit']
 for k,n in summary['counts'].items():assert n==sum(int(v[k]or 0)for v in readtable('mirror'))
 assert summary['counts']['changes']==read(docs/'exposure.json')['modifications']
 return closed
def endpoint(root,files):
 cfg=read(docs/'confirm.json');rows=readtable('worlds-confirm')
 prefix=read(root/'pool.gz')['worlds']['final'][:cfg['n']]
 assert [r['seed']for r in prefix]==[int(v['seed'])for v in rows]
 c=Counter();j=0
 for n,m in enumerate(readtable('mirror')):
  name=f'{n:04d}.gz';p=root/'accepted/confirm'/name
  raw=read(p);rec=read(root/'receipt/confirm'/name)
  assert int(m['batch'])==n and m['source']==rec['input']==sha(p)
  assert rec['reader']==sha(here/'audit2.py')
  assert len(rec['rows'])*2==len(raw['reads'])==len(raw['refs'])
  assert raw['mode']==sha(docs/'confirm.json')
  for i,y in enumerate(rec['rows']):
   expect=rows[j];j+=1;s=int(expect['seed'])
   assert y[0]==s and len(y[1])==int(expect['changed'])
   for a,label in enumerate('LC'):
    entry=raw['reads'][2*i+a];ref=raw['refs'][2*i+a]
    assert entry['seed']==ref[0]==s and entry['path']==ref[2]
    assert entry['hash']==ref[3]==files[ref[2]]==y[6+a]==expect['hash'+label]
    assert entry['status']==y[4+a]==expect['status'+label]and entry['metrics']==y[2+a]
    for key,v in entry['metrics'].items():assert str(v)==expect[key+label]
    if entry['alias']:
     assert a==1 and expect['hashC']==expect['hashL']
     c['shared']+=1
    elif entry['status']=='NativeFailure':
     assert entry['verification']=='unresolved'
     c['failed']+=1
    else:
     assert entry['verification']==('FULL-prefix'if entry['status']=='ActionLimit'else 'FULL')
     c['reader_files']+=1;c['full_fights']+=entry['battles']
     for t in 'bc':
      assert entry['counts'].get(t+'_submitted',0)==entry['counts'].get(t+'_passed',0)
      c[t+'inner']+=entry['counts'].get(t+'_passed',0)
 assert j==len(rows)==cfg['n']
 for k,v in c.items():assert v==read(docs/'audit-confirm.json')['cost'][k]
 print('Endpoint receipts',j,dict(c))
def panels(root):
 assays=read(docs/'assays.json');used=set()
 bank={tuple(x[:2])for x in read(root/'pool.gz')['keys']['dev']}
 for panel,rows in [('random',readtable('conditional-worlds')),('retest',readtable('case-worlds')),('stack',readtable('stack-worlds')+readtable('stack-case'))]:
  counts=Counter();filtered=0
  for i,row in enumerate(rows):
   f=f'{i:05d}.gz';p=root/'tasks'/panel/f
   meta=read(p);proof=read(root/'proof'/panel/f);raw=read(root/'fights'/panel/f)
   assert proof['plan']==raw['plan']==sha(p)
   assert proof['ref']['hash']==sha(root/'fights'/panel/f)==row['file'if panel=='random'else 'proof']
   assert meta['summary']['source']['seed']==int(row['seed'])
   assert proof['total']==len(raw['rows'])==len(proof['receipts'])
   if not meta['groups']:
    assert row['excluded']and not raw['rows'];filtered+=1;continue
   g,=meta['groups'];byname={v['name']:{}for v in g['styles']};n=len(g['targets'])
   for t in g['targets']:
    k=tuple(t['key']);assert k in bank and k not in used and t['hp']=='actual'
    used.add(k);counts['keys']+=1
   for v,r in zip(raw['rows'],proof['receipts'],strict=True):
    assert v['req']==r[0]and v['boundary']==r[1]and v['win']==r[2][0]and v['end']==r[2][1]
    assert v['g']==0 and 0<=v['k']<n
    for label in v['n']:
     bucket=byname[label];assert v['k']not in bucket;bucket[v['k']]=int(v['win'])
    counts['fights']+=1;counts['deaths']+=int(not v['win'])
    for t in 'bc':
     z=v['counts'];assert z.get(t+'_submitted',0)==z.get(t+'_passed',0)
     counts[t]+=z.get(t+'_passed',0)
   for v in byname.values():assert set(v)==set(range(n))
   if panel=='stack':
    for k in ['0t','0a','tt','ta','ut','ua']:assert sum(byname[k].values())==int(row[k[0]+k[1].upper()])
   else:
    for k,b in [('t','T'),('a','A')]:
     assert sum(byname[k].values())==int(row[b if panel=='random'else k+'_wins'])
   if panel=='retest':
    assert ''.join('d-+w'[2*byname['t'][j]+byname['a'][j]]for j in range(n))==row['raw_signs']
  for k,v in counts.items():assert v==assays['conditions'][panel][k],(panel,k,v)
  print(panel,dict(counts),'excluded',filtered)
 assert len(used)==assays['keys']
if __name__=='__main__':
 assert __debug__
 if arch:verify(False)
 seal=lightweight()
 if '--heavy'in sys.argv:
  root=repo.parent/'sts2-assets'/seal['assets']
  assert sha(root/'closed.json')==sha(docs/'closed.json')
  inv=root/seal['inventory']['path'];assert sha(inv)==seal['inventory']['hash']
  idx={k:h for k,n,h in read(inv)}
  endpoint(root,idx);panels(root)
 print('Receipt checks passed')
