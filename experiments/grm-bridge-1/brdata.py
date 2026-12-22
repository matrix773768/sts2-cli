"""Partition parents before selecting public menus and forking. All losses are masked separately."""
from brbase import *
from brpanel import source,public,query,supported
from brold import check
from brplay import produce,result
def rows(k):return read(U/f'design/{k}.gz')
def slot(k,i):return U/f'data/{k}/{i:05d}.gz'
def split():
 cfg=lock('protocol');sizes=cfg['sizes']
 a=unbind(lock('history')['old']);ref={r['seed']:r for r in a['roots']if r['eligible']}
 tr=[r for r in a['pool']if r['block']>=3584]
 assert len(ref)==768 and len(tr)==8192
 groups=[[],[]]
 for r in tr:groups[int(r['seed']in ref)].append(r)
 for i,g in enumerate(groups):rng('rank',i).shuffle(g)
 pools={};t=sum(sizes[k]for k in ['fit','discovery','development'])
 for k in ['development','discovery','fit']:
  n=sizes[k];m=min(n,round(len(ref)*n/t),len(groups[1]))
  sel=groups[1][:m]+groups[0][:n-m]
  groups[1]=groups[1][m:];groups[0]=groups[0][n-m:];rng('order',k).shuffle(sel)
  pools[k]=[dict(r,parent='V',section=k,old=ref.get(r['seed']))for r in sel]
 assert len(set(x['seed']for zz in pools.values()for x in zz))==t
 put(U/'split.gz',pools)
 tag('allocation',dict(pool=bind(U/'split.gz'),order='permuted within old completeness stratum',roots={k:[len(v),sum(r['old']is not None for r in v)]for k,v in pools.items()}))
def choose_parent(r):
 import bv,public8
 a=source(r);w=a['world'];s=r['seed'];check(a,s)
 opts=list(public8.candidates(a));x=r.get('old');section=r['section']
 if not opts:return dict(r,blocked='no menu')
 if x:t=x['step']
 else:t=opts[int(rng('regular-menu',section,s).integers(len(opts)))]['step']
 q=query(a,t);b=q['decision']['base']
 assert w['tape'][t]==b
 return dict(r,step=t,base=b,query=sig(q),prefix=sig(w['tape'][:t]))
def prepare(k):
 p=U/f'design/{k}.gz'
 if p.exists():return rows(k)
 pool=unbind(lock('allocation')['pool'])[k];t=time.monotonic()
 with ProcessPoolExecutor(3)as pp:
  roots=[]
  for i,r in enumerate(pp.map(choose_parent,pool,chunksize=5),1):
   roots.append(r)
   if i%128==0:update(k+'-bind',i,len(pool),t)
 from brreserve import fill
 roots=fill(k,roots)
 put(p,roots)
 print('bound',len(roots),Counter(r.get('blocked')for r in roots))
 return roots
def launch(k,n=7):
 roots=prepare(k)
 jobs=[[f'branch/{k}/{i}',r['seed'],'L',[r['step'],i,r['query']]]for r in roots if not r['old']and 'blocked'not in r for i in range(4)if i!=r['base']]
 put(U/f'plan/{k}.gz',jobs)
 produce(k+'branches',jobs,workers=n,n=48)
def retrieve(r,j):
 s=r['seed'];i=r['base']
 if r.get('old'):
  ref=r['old']['refs'][j];return V/ref[2],ref[3]
 if i==j:return (V if r['parent']=='V'else U)/r['path'],r['source']
 h=receipts(r['section'])[s,j]
 return U/f"branch/{r['section']}/{j}/{s}-L.gz",h
@lru_cache(None)
def receipts(k):
 return {(r[0],int(Path(r[2]).parent.name)):r[3]for r,z in result(k+'branches')}
def pack(job):
 import bv
 k,idx,r=job;p=slot(k,idx)
 if p.exists():return read(p)['mask']
 if 'blocked'in r:
  put(p,dict(r=r,mask=[False]*4));return [False]*4
 t=r['step'];s=r['seed'];val=[];refs=[];same=None;prefix0=None
 for j in range(4):
  f,h=retrieve(r,j);assert fh(f)==h
  a=read(f);q=check(a,s,t,j);w=a['world'];pr=sig(w['tape'][:t])
  if j==0:same=q;prefix0=pr
  assert pr==prefix0 and same==q and sig(q)==r['query']
  fs=[z for z in w['settled']if z['entry_step']>t]
  nxt=fs[0]if fs else None
  val.append(dict(win=None if a['status']=='ActionLimit'else int(a['status']=='Boss2Clear'),act1=int(bool(w['act2_milestones']['boss1']))if a['status']!='ActionLimit' or w['act2_milestones']['boss1']else None,
   first={k:nxt[k]for k in ['room','entry','enc','hp','win']}if nxt else None,status=a['status']))
  refs.append([f.relative_to(ROOT).as_posix(),h,a['signature']])
 mask=[z['win']is not None for z in val]
 put(p,dict(r=r,view=public(same),refs=refs,labels=val,mask=mask,prefix=pr))
 return mask
def compile_set(k):
 rr=rows(k);start=time.monotonic()
 with ProcessPoolExecutor(3)as pp:
  masks=[]
  for i,z in enumerate(pp.map(pack,[(k,i,r)for i,r in enumerate(rr)],chunksize=6),1):
   masks.append(z)
   if i%128==0:update(k+'-pack',i,len(rr),start)
 put(U/f'data/{k}.json',dict(rows=len(rr),ok=sum(map(all,masks)),hashes=[fh(slot(k,i))for i in range(len(rr))]))
 print('four branches',k,len(rr),sum(map(all,masks)),now())
def sourcebank(k):
 y=read(U/f'data/{k}.json')
 for i,h in enumerate(y['hashes']):
  p=slot(k,i);assert fh(p)==h
  x=read(p)
  if 'view'in x:yield i,x
 if k=='discovery':
  for i,x in sourcebank('spare'):yield len(y['hashes'])+i,x
if __name__=='__main__':
 with job():
  if sys.argv[1]=='split':split()
  else:
   for k in sys.argv[2:]:
    if sys.argv[1]=='run':launch(k)
    compile_set(k)
