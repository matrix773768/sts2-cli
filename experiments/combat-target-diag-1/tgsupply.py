"""No new natural worlds. Replay sealed physical donor tapes only, preselect by opening roster."""
from pobase import *
import polab,poentry,multiprocessing as mp,historical
from reader import Dataset
@lru_cache(1)
def ds():return Dataset('n32768')
def acquire(i):
 rec=ds().record(i);seed,role,name,h,n=rec['ref'][:5];f=U/name
 assert rec['source']!='BV8' and f.resolve().is_relative_to(U) and fh(f)==h and f.stat().st_size==n
 a=read(f)
 assert a['seed']==seed==rec['seed']==a['world']['world'] and a['verified'] and a['verification']=='FULL'
 return a
def replay(i):
 a=acquire(i);w=a['world']
 r=historical.playback(a['seed'],w['tape'],only=True)
 target=[]
 for j,(s,f)in enumerate(zip(r['snap'],w['settled'],strict=True)):
  b=poentry.encounter(a,j)
  assert s[0]==len(b['prefix'])and s[1]==[f[k]for k in ('enc','room','boss')]and s[2]==f['entry']and s[4]==b['act']
  if s[3]>1:target.append(j)
 return [i,a['seed'],target,sig(r['snap']),ds().record(i)['ref']]
def reserve():
 from od_ids import canon
 blocked=set()
 for reg in [PD/'roster.gz',P1D/'roster.gz',ZD/'roster.gz',Y/'registry.gz']:
  f=read(reg)
  for group in f['worlds'].values():
   for t in group:blocked.update([t['seed'],t['low32']])
 sets=[]
 for s in ['n8192','pilot','development']:
  t=Dataset(s);sets.extend(t.record(i)['seed'] for i in range(len(t)))
 assert ds().data['worlds'][:8192]==Dataset('n8192').data['worlds']
 for s in sets:blocked.update((s,canon(s)['low32']))
 for s in read(PD/'trigger.json'):
  blocked.update((s['s'],canon(s['s'])['low32']))
 # All OD1 roles were assigned with global full-seed and low32 exclusion. Recheck the unused suffix explicitly.
 used=set()
 pool=[]
 for i in range(len(ds())):
  row=ds().record(i);u=canon(row['seed'])
  keys=[u['seed'],u['low32']]
  assert not set(keys)&used and len(set(keys))==2
  used.update(keys)
  if i>=24576 and row['source']!='BV8'and not blocked.intersection(keys):pool.append([i,u])
 pool.sort(key=lambda t:sig(['TARGET-v4-scan',ZIPHASH,t[1]]))
 assert len(pool)>=1200
 return dict(snapshot=ds().hash,pool=pool[:1200],domain=len(pool),previous=fh(PD/'roster.gz'),blocked=len(blocked),
          uses='OD1 official historical tapes only, pre-existing suffix. No tuning, no XL blind reveal; opening live count >=2, first eligible ancestors in frozen order, scan cap 1200, no replacement after lock.')
def run(tag,build,workers='6'):
 path=Q/'supply'/tag
 if tag.startswith('test'):ids=[29854,31001,27011]
 else:
  z=read(Q/'supply/scan-lock.json')if (Q/'supply/scan-lock.json').exists()else reserve();put(X/'scan-lock.json',z);put(Q/'supply/scan-lock.json',z)
  ids=[r[0]for r in z['pool']]
 if path.exists():assert read(path/'start.json')['desc']==ids and read(path/'build.json')['binary']==polab.engine(build)
 else:polab.prepare(path,build,ids)
 sys.path.insert(0,str(HERE));assert Path(polab.__file__).parent==HERE
 rows=[]
 with ProcessPoolExecutor(int(workers),initializer=polab.boot,initargs=(path,mp.Value('i',0)))as pool:
  for row in pool.map(replay,ids):
   rows.append(row)
   if len(rows)%64==0:check();progress('opening roster only',n=len(rows))
 assert len(set(x[1]for x in rows))==len(rows)
 put(path/'rows.gz',rows)
 print(now(),'scanned',len(rows),'eligible',sum(bool(x[2])for x in rows),'entries',sum(len(x[2])for x in rows))
