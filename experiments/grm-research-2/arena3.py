"""New card policies and exact common-path accounting for development. Historical aliases require two public passes."""
from arena2 import index,assignment
from base2 import *
from pilot2 import result,block
from rules2 import Player,cold,select
def qualify_live(q):
 from od_models import qualify
 from handoff2 import transition
 return 'candidate'if transition(q,qualify)else qualify(q)
def qualify_ref(q):
 from od_models import qualify
 why=qualify(q)
 if why=='post_boss'and (q['public']['floor'],q['public']['act'])==(16,1):
  if qualify({**q,'after':False})=='candidate':return 'candidate'
 return why
def boot(name):
 global ww,model
 import bv,world as ww,prefix8
 ww.U=prefix8.U=U;ww.safe=guard;ww.start()
 model=Player(name)
def replay(name):
 global rw,ref
 import bv,read_world as rw
 rw.start();ref=Player(name);rw.score=ref.check
def alias(ref,controller,ischeck):
 import public8 as pub
 cfg=controller.cfg
 assert cfg['pool']=='hist' and cfg['reuse']
 a=read(V/ref[2]);w=a['world'];qs={v['step']:v for v in a['query']};ms={v['step']:v for v in a['model_requests']}
 assert a['seed']==ref[0]and a['arm']=='L'and not a['model']and not a['forced'] and a['verified']and a['verification']=='FULL'
 extra=[]
 for x in w['rows']:
  if x['ov']['kind']!='card':continue
  t=x['step'];v=qs[t];q=pub.query(w,x,v);base=x['ov']['base']
  assert v['hash']==sig(q) and w['tape'][t]==base==x['action']==ms[t]['choice']
  if (qualify_ref if ischeck else qualify_live)(q)!='candidate':continue
  j=(cold if ischeck else select)(cfg,q)
  extra.append([t,j,base])
  if j!=base:return None
 return extra
def launch(j):
 from od_models import qualify
 w,s,k,ref=j;ww.safe()
 ww.loaded=None if k=='L'else model;ww.qualify=qualify if k=='L'else qualify_live
 if ref:
  assert ref['seed']==s and fh(V/ref['path'])==ref['source']
  r=[s,k,ref['path'],ref['source'],ref['size'],0.,0,0]
  if k=='L'or alias(r,model,False)is not None:return r
 return ww.one([w,s,k,None])
def independent(r):
 from od_models import qualify
 oldpath=r[2].startswith('training/');rw.U=V if oldpath else U
 clone=oldpath and r[1]!='L'
 rw.qualify=qualify if r[1]=='L'or clone else qualify_ref
 z=rw.read_one([r[0],'L',*r[2:]]if clone else r)
 a=read(rw.U/r[2]);ms=a['model_requests']
 assert a['model']==(None if r[1]=='L'or clone else ref.identity)
 z['changed']=[m['step']for m in ms if m['kind']=='card'and m['choice']!=m['base']]
 z['cards']=[[m['step'],m['choice'],m['base']]for m in ms if m['kind']=='card'and m['reason']=='candidate']
 z['post']=[[m['step'],m['choice'],m['base']]for m in ms if m['kind']=='card'and m['reason']=='post_boss']
 z['alias']=clone
 if clone:
  z['arm']=r[1];z['cards']=alias(r,ref,True);assert z['cards']is not None
 return z
def point(pair,mode):
 s=pair[0][0];a,b=[read((V if r[2].startswith('training/')else U)/r[2])for r in pair]
 x,y=[v['world']for v in (a,b)]
 t=mode
 assert x['tape'][:t]==y['tape'][:t]and x['tape'][t]!=y['tape'][t]
 q,u=[next(v for v in r['query']if v['step']==t)for r in (a,b)]
 assert q==u
 return [s,t,q['hash'],x['tape'][t],y['tape'][t]]
def contest(name,workers=8,d=24,readers=2,limit=0):
 cfg=lock(name);a=assignment(cfg);arm=cfg['arm'];assert cfg['name']==name
 if limit:a=a[:limit]
 t=time.monotonic();pfx='race/'+name
 with ProcessPoolExecutor(workers,initializer=boot,initargs=(name,))as pp,ProcessPoolExecutor(readers,initializer=replay,initargs=(name,))as rp:
  skip=0
  for j in range(0,len(a),d):
   guard()
   work=[[pfx,s,k,m if k=='L'or cfg.get('reuse')else None]for s,m in a[j:j+d]for k in ('L',arm)]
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
   pairs=[]
   for idd,(l,r) in enumerate(zip(out[::2],out[1::2],strict=True)):
    assert l['seed']==r['seed']and not l['changed']
    if not r['changed']:assert l['signature']==r['signature']
    else:
     s0=r['changed'][0];pairs.append(point(refs[2*idd:2*idd+2],s0))
     assert next(x for x in l['cards']+l['post']if x[0]==s0)[1]==next(x for x in r['cards']if x[0]==s0)[2]
   put(dest,dict(pairs=pairs,tasks=work,mode=fh(X/(name+'.json')),refs=refs,reads=out,h=h,seconds=mid-t1,extra=time.monotonic()-mid))
   update(name,j+len(work)//2-skip,len(a)-skip,t,block=j//d,battles=sum(x['battles']for x,z in zip(out,work)if not x['path'].startswith('training/')),hoursleft=round(left()/3600,3))
if __name__=='__main__':
 with job():contest(sys.argv[1],*map(int,sys.argv[2:]))
