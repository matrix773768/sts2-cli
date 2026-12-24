"""Cold, uninstrumented replay using the frozen deployment binary, never producing training data."""
from pobase import *
import polab as lab,poeval,multiprocessing as mp
from porows import semantic
from pocold import field_diff
def replay(item):
 tag,s=item
 a=poeval.source(tag,'L',s)
 if not a:return dict(tag=tag,seed=s,reason='original unresolved')
 b=lab.full(s,{})
 out=lab.base/'cold'/tag/f'{s}.gz'
 put(out,lab.encode(b),level=1)
 u=semantic(a);v=semantic(read(out))
 assert u==v,(s,field_diff(u,v))
 return dict(tag=tag,seed=s,digest=sig(u),tape=sig(b['world']['tape']),artifact=bind(out,lab.base),
     roots=len(u['search']),proof=b['proof']['counts'],steps=len(b['world']['tape']))
def run(label,n,*tasks):
 assert label.isalnum()
 records=[]
 path=Q/'formal'/label
 for t in tasks[::-1]:
  plan=read(Q/'plans'/f'{t}.json')
  assert plan['arms']['L']==dict(mode=0)
  assert fh(Q/'runs'/t/'data.gz')==read(Q/'review'/t/'done.json')['link']
  records.extend([(t,s)for s in plan['seeds'][:int(n)][::-1]])
 lab.prepare(path,'frozen',dict(tasks=tasks,head=n))
 slots=mp.Value('i',0)
 with ProcessPoolExecutor(min(len(records),5),initializer=lab.boot,initargs=(path,slots))as pool:
  rows=list(pool.map(replay,records))
 put(path/'done.json',rows)
 print('formal',label,len(rows),sum(r.get('roots',0)for r in rows),now())
