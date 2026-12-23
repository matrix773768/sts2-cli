"""Original arena3 protocol, with original-engine technical unknowns preserved."""
from arena3 import *
import arena3,safety2
def launch(j):
 return safety2.check(j[:3]+[None],arena3.ww,arena3.launch,j)
def independent(r):
 if r[2].startswith('technical/'):return safety2.absent(r)
 return arena3.independent(r)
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
    if 'NativeFailure'in (l['status'],r['status']):continue
    if not r['changed']:assert l['signature']==r['signature']
    else:
     s0=r['changed'][0];pairs.append(point(refs[2*idd:2*idd+2],s0))
     assert next(x for x in l['cards']+l['post']if x[0]==s0)[1]==next(x for x in r['cards']if x[0]==s0)[2]
   put(dest,dict(pairs=pairs,tasks=work,mode=fh(X/(name+'.json')),refs=refs,reads=out,h=h,seconds=mid-t1,extra=time.monotonic()-mid))
   update(name,j+len(work)//2-skip,len(a)-skip,t,block=j//d,battles=sum(x['battles']for x,z in zip(out,work)if not x['path'].startswith('training/')),hoursleft=round(left()/3600,3))
if __name__=='__main__':
 with job('-'.join(['arena3',*sys.argv[1:]])):safety2.recycle(contest,sys.argv[1],*map(int,sys.argv[2:]))
