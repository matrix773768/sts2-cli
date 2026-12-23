"""Streaming native A/B with independent second reader, restart only same job IDs."""
from base2 import *
from rules2 import Player
from pilot2 import block,result
def boot(name):
 global ww,model
 import bv,world as ww,prefix8
 ww.U=prefix8.U=U;ww.safe=guard;ww.start()
 model=Player(name)
def replay(name):
 global rw,ref
 import bv,read_world as rw
 rw.start();ref=Player(name);rw.score=ref.check
def launch(j):
 w,s,k,ref=j
 ww.loaded=None if k=='L'else model
 if ref:
  assert k=='L'and ref['seed']==s and fh(V/ref['path'])==ref['source']
  a=read(V/ref['path']);assert a['arm']==k and a['seed']==s and not a['forced']and not a['model']
  return [s,k,ref['path'],ref['source'],ref['size'],0.,0,0]
 return ww.one([w,s,k,None])
def independent(r):
 rw.U=V if r[2].startswith('training/')else U
 z=rw.read_one(r);a=read(rw.U/r[2]);ms=a['model_requests']
 assert a['model']==(ref.identity if r[1]!='L'else None)
 z['changed']=[m['step']for m in ms if m['kind']=='card'and m['choice']!=m['base']]
 z['cards']=[[m['step'],m['choice'],m['base']]for m in ms if m['kind']=='card'and m['reason']=='candidate']
 return z
def assignment(cfg):
 name=cfg['name'];arm=cfg['arm'];k=cfg['pool'];length=cfg['n'];i=cfg['start'];u=i+length
 if k=='hist':
  from menus2 import sources
  a=[[x['seed'],x]for x in sources()[i:u]]
 else:a=[[s,None]for s in ids(k)[i:u]]
 assert len(a)==length and sig([s for s,_ in a])==cfg['order']
 return a
def index(name,k,i,n,arm,**kw):
 if k=='hist':
  from menus2 import sources
  a=[x['seed']for x in sources()[i:i+n]]
 else:
  assert not k.startswith('final')
  a=ids(k)[i:i+n]
 assert len(set(a))==n and arm!='L'
 tag(name,dict(name=name,pool=k,start=i,n=n,arm=arm,order=sig(a),at=now(),**kw))
def contest(name,workers=8,d=24,readers=2,limit=0):
 cfg=lock(name);a=assignment(cfg);arm=cfg['arm'];assert cfg['name']==name
 if limit:a=a[:limit]
 t=time.monotonic();pfx='race/'+name
 with ProcessPoolExecutor(workers,initializer=boot,initargs=(name,))as pp,ProcessPoolExecutor(readers,initializer=replay,initargs=(name,))as rp:
  skip=0
  for j in range(0,len(a),d):
   guard()
   work=[[pfx,s,k,m if k=='L'else None]for s,m in a[j:j+d]for k in ('L',arm)]
   dest=block(name,j//d);h=health()
   if dest.exists():
    z=read(dest);assert z['tasks']==work and z['mode']==fh(X/(name+'.json'))
    for r in z['refs']:assert fh((V if r[2].startswith('training/')else U)/r[2])==r[3]
    skip+=len(work)//2;continue
   t1=time.monotonic();refs=[None]*len(work);vals=refs.copy()
   jobs={pp.submit(launch,w):i for i,w in enumerate(work)}
   for job0 in as_completed(jobs):
    i=jobs[job0];refs[i]=job0.result();vals[i]=rp.submit(independent,refs[i])
   mid=time.monotonic()
   out=[v.result()for v in vals]
   for l,r in zip(out[::2],out[1::2],strict=True):
    assert l['seed']==r['seed']and not l['changed']
    if not r['changed']:assert l['signature']==r['signature']
    else:
     s0=r['changed'][0];assert next(x for x in l['cards']if x[0]==s0)[1]==next(x for x in r['cards']if x[0]==s0)[2]
   put(dest,dict(tasks=work,mode=fh(X/(name+'.json')),refs=refs,reads=out,h=h,seconds=mid-t1,extra=time.monotonic()-mid))
   update(name,j+len(work)//2-skip,len(a)-skip,t,block=j//d,battles=sum(x['battles']for x,z in zip(out,work)if not z[3]),hoursleft=round(left()/3600,3))
def first():
 if not (X/'skip2.json').exists():index('skip2','hist',0,768,'S',rule='none',acts=[2],note='Development intervention: no standard second-act takes')
if __name__=='__main__':
 with job():
  if sys.argv[1]=='skip2':first()
  contest(sys.argv[1],*map(int,sys.argv[2:]))
