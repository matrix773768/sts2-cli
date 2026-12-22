"""Read-only, Python 3.10+. Use --data and --inputs only on the original local machine."""
import argparse,csv,json,gzip,hashlib,sys
from pathlib import Path
from itertools import chain
from collections import Counter
X=Path(__file__).resolve().parent
W=X.parents[2] if X.parent.name=='docs' else X.parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def safe(base,k):
 p=(base/k).resolve()
 assert base in p.parents and p==base/k and p.is_file()
 return p
def doc(k):
 p=safe(X,k)
 return json.loads(gzip.decompress(p.read_bytes())if k.endswith('.gz')else p.read_bytes())
def read(k):
 with safe(X,'tables/'+k+'.csv').open(encoding='utf-8-sig')as f:return list(csv.DictReader(f))
def show_file(k,h):assert sha(safe(X,k))==h,k
def seal():
 meta=doc('SEAL.json')
 show_file('MANIFEST.json',meta['manifest'])
 items=doc('MANIFEST.json')['local']
 for k,(n,h) in items.items():
  show_file(k,h);assert (X/k).stat().st_size==n
 assert meta['local_count']==len(items) and meta['local_bytes']==sum(v[0] for v in items.values())
 print('local',len(items),meta['manifest'])
def handoff():
 seen=set()
 for item in (X/'handoff/SHA256SUMS').read_text().splitlines():
  h,k=item.split('  ',1)
  assert k not in seen;seen.add(k);show_file('handoff/'+k,h)
 for k,h in doc('base.json')['kit'].items():show_file(k,h)
 for name in ['plan','freeze','alignment','analysis-lock','twin-lock']:
  f=name+'.json';show_file(f,(X/(name+'.sha256')).read_text().split()[0])
  for k,h in doc(f)['files'].items():show_file(k,h)
 assert doc('freeze.json')['plan']==sha(X/'plan.json')
 for k in ('reveal','verification','truth-check'):show_file('freeze.json',doc(k+'.json')['freeze'])
 show_file('reveal.json',doc('recount.json')['main'])
 for k,h in doc('reveal.json')['tables'].items():show_file('tables/'+k+'.csv',h)
 for t,y in doc('verification.json')['audit'].items():
  for key,stem in [('cold','verified'),('score','scored'),('audit','audit')]:show_file(stem+'-'+t+'.json',y[key])
def reconcile():
 data=doc('four-sides.json.gz');main=doc('reveal.json');scores=read('score-index')
 ids={t['request']+'@'+t['arm']:t for t in scores}
 assert len(ids)==len(scores)==1059
 assert sum(int(z['n'])for z in scores)==sum(x['logical']for x in doc('verification.json')['audit'].values())==33863424
 assert len(data)==7*(5*2+1+7)
 history={};series={}
 for k,s in data.items():
  p,l,u,b,e=k.split('@')[0].split('_')
  m=k.split('@')[1]
  t=ids[k];assert p in ('prior','prior32','primary')
  octets=bytes.fromhex(s)
  assert sum(x.bit_count()for x in octets)==int(t['hit'])and len(octets)*8==int(t['n'])
  group=[int((x>>i)&15==15) for x in octets for i in (0,4)]
  series[m,p,int(l),int(u),int(b) if e=='clean' else 'twin']=group
 for t in read('curves'):
  m=t['arm'];l=int(t['level']);u=int(t['dose'])
  g=series[m,'primary',l,u,64]
  assert len(g)==14336 and sum(g)==int(t['hit']) and sum(series[m,'prior32',l,u,64])==int(t['prior32'])
  history.setdefault(m,[]).append(g)
 for t in read('budgets'):
  b=t['budget'];m=t['arm']
  a=series[m,'primary',5,8192 if m in ('DH','DV')else 16384,int(b)if b.isdigit()else b]
  assert sum(a)==int(t['hit'])
 for t in read('retention'):
  if t['seed']!='all':continue
  h=history[t['arm']];c=Counter(zip(h[int(t['start'])],h[int(t['end'])]))
  assert [c[i,j]for i,j in [(1,1),(1,0),(0,1),(0,0)]]==[int(t[k])for k in ('keep','lost','gained','neither')]
 for m,val in [('DH',4083),('DV',3336)]:assert sum(series[m,'prior',5,8192,64])==val
 for label,m,z in [('primary','DH','B0'),('secondary','T','BS')]:
  q=Counter(zip(history[m][-1],history[z][-1]));r=main[label]
  for i,k in enumerate(['neither','gained','lost','keep']):assert q[divmod(i,2)]==r[k]
  assert (q[0,1]-q[1,0])/14336==r['delta']
  print(label,m,z,r['pre'],r['post'],q[0,1],q[1,0],r['delta'])
 def key(x):return tuple(x[k]for k in ('arm','panel','level','dose','budget','input'))
 seeds=Counter();routes=Counter()
 for target,name in [(seeds,'by-seed'),(routes,'routes')]:
  for r in read(name):
   for k in ('n','hit'):target[key(r),k]+=int(r[k])
 rows=read('points')
 for t in rows:
  a,p,l,u,b,e=key(t);v=ids[f'{p}_{l}_{u}_{b}_{e}@{a}']
  for k in ('n','hit'):
   assert int(t[k])==seeds[key(t),k]==int(v[k])
   if not p.startswith('dev'):assert routes[key(t),k]==int(t[k])
  assert int(t['reads'])==int(t['read_unique'])+int(t['reads_again']) and int(t['failed'])==sum(int(t[f'e{k}'])for k in range(1,11))
 lookup={key(x):x for x in rows}
 for r in read('retro'):
  m=r['arm'];i=int(r['course']);l=5 if r['moment']=='post'else i
  d=0 if r['moment']=='pre'else ([1024]*5+[8192]if m in ['DH','DV']else [16384,24576,32768,24576,16384,16384])[l]
  x=lookup[m,'retro'+str(i),str(l),str(d),'64','clean']
  assert r['hit']==x['hit']and r['n']==x['n']=='896'
 for t in read('errors'):
  if t['input']=='clean':
   assert int(t['certified'])+int(t['noncert_right'])==int(t['right'])
   assert int(t['perfect'])==sum(series[t['arm'],'primary',int(t['level']),int(t['dose']),int(t['budget'])])
  assert int(t['right'])==int(lookup[key(t)]['hit'])
  assert sum(int(t[k])for k in ('illegal','timeout','over','abstain'))==int(lookup[key(t)]['failed'])
 print('reconciled',len(data),'masks',len(rows),'regular summaries')
def data(root):
 ledger=doc('EXTERNAL.json.gz')
 for k,(n,h) in ledger.items():
  p=safe(root,k);assert p.stat().st_size==n and sha(p)==h,k
 for row in read('score-index'):assert ledger[row['record']][1]==row['sha']
 for r in ('DH','DV','symbol'):
  for name,q in doc('answers-'+r+'.json')['receipts'].items():
   if r=='symbol':
    for k,h in q['hashes'].items():assert ledger['pred/symbol/'+name+'/'+k+'.npz'][1]==h
   else:assert ledger['pred/'+r+'/'+name+'.npz'][1]==q['sha']
 print('external',len(ledger),sum(v[0]for v in ledger.values()))
def inputs(work):
 base=doc('base.json')
 for k,h in {**base['inputs'],**base['base']['files']}.items():
  assert not any(x in k.lower()for x in ['l6','challenge','private'])
  assert sha(safe(work,k))==h,k
 print('frozen sources',len(base['inputs']))
def main():
 assert __debug__
 p=argparse.ArgumentParser();p.add_argument('--inputs',action='store_true');p.add_argument('--data',action='store_true');p.add_argument('--recount',action='store_true')
 p.add_argument('--workspace',type=Path,default=W)
 a=p.parse_args();w=a.workspace.resolve()
 seal();handoff();reconcile()
 if a.inputs:inputs(w)
 if a.data:data(w/'sts2-assets/experiment-logs/grm-bind-1/run01')
 if a.recount:
  assert W==w and (X.parent.name=='docs' or Path.cwd()==X)
  import os
  os.chdir(X)
  import audit_stats
  assert audit_stats.recalc()==doc('recount.json')['check']
  print('5000 resamples, draws and seed/structure deletions match')
if __name__=='__main__':main()
