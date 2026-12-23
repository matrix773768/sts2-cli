"""Prospective paired natural evaluation. A common tape is reusable only by double proof of identical choices."""
from base2 import *
from pilot2 import block
import arena3,arena4,safety2
from choice2 import Policy
def boot(name):
 global shadow
 arena3.Player=Policy;arena3.boot(name)
 shadow=Policy(name)
 orig=arena3.ww.choose
 def decision(q):
  v,m=orig(q)
  if arena3.ww.arm=='L'and q['decision']['kind']=='card'and arena3.qualify_live(q)=='candidate':
   assert q['decision']['base']==v
   if not track or track[-1][1]==track[-1][2]:
    track.append([q['step'],shadow.live(q),v])
  return v,m
 arena3.ww.choose=decision
def boot_reader(name):
 global reader
 arena3.Player=Policy;arena3.replay(name);reader=Policy(name)
def offline(controller,ref,cold):
 import public8
 controller.reset();v=read(U/ref[2]);assert v['seed']==ref[0]and v['arm']=='L'and not v['model']and not v['forced']
 qs={q['step']:q for q in v['query']};a=[]
 for r in v['world']['rows']:
  if r['ov']['kind']!='card':continue
  t=r['step'];h=qs[t];q=public8.query(v['world'],r,h)
  assert sig(q)==h['hash']and r['action']==q['decision']['base']
  if (arena3.qualify_ref if cold else arena3.qualify_live)(q)!='candidate':continue
  j=controller.reference(q) if cold else controller.live(q)
  a.append([t,j,r['action']])
  if j!=r['action']:break
 return a
def matched(j):
 global track
 l,r,duplicate=j;track=[];shadow.reset();arena3.model.reset()
 cached=(U/l[0]/(str(l[1])+'-L.gz')).exists()
 ref=arena4.launch(l)
 technical=ref[2].startswith('technical/')
 if cached and not technical:track=offline(shadow,ref,False)
 if technical:track=[]
 branch=bool(track and track[-1][1]!=track[-1][2])
 if duplicate or technical or branch:
  arena3.model.reset();other=arena4.launch(r)
 else:other=[ref[0],r[2],*ref[2:5],0.,0,0]
 return [ref,other,track]
def check(j,info):
 a,b,choices=info;l,r,duplicate=j
 assert a[:2]==l[1:3] and b[:2]==r[1:3]and l[1]==r[1]and l[-1]==r[-1]==None
 arena3.ref.reset();x=arena4.independent(a);assert not x['changed']
 bad=x['status']=='NativeFailure'
 if not bad:assert choices==offline(reader,a,True)
 else:assert choices==[]
 step=choices[-1][0]if choices and choices[-1][1]!=choices[-1][2]else None
 same=a[2]==b[2]
 assert same==(not duplicate and not bad and step is None)
 if same:
  assert b[3:5]==a[3:5] and b[5:]==[0.,0,0]
  y=dict(x,arm=r[2],alias=True,cards=choices,reader_cpu=0,post=[])
 else:
  arena3.ref.reset();y=arena4.independent(b)
 point=[]
 if not bad and y['status']!='NativeFailure':
  if step is None:assert not y['changed']and x['signature']==y['signature']
  else:
   assert y['changed'][0]==step
   point=arena3.point([a,b],step)
   assert point[-2:]==choices[-1][1:][::-1]
 return [x,y,point]
def part(name,start,stop):
 cfg=lock(name);pfx='race/'+name;d=cfg['batch'];k=cfg['arm']
 assert k=='R'and cfg['name']==name and start%d==0
 assigned=arena3.assignment(cfg)
 with ProcessPoolExecutor(cfg['workers'],initializer=boot,initargs=(name,))as pp,ProcessPoolExecutor(cfg['readers'],initializer=boot_reader,initargs=(name,))as rp:
  t=time.monotonic()
  for j in range(start,stop,d):
   h=guard();p=block(name,j//d);work=[[[pfx,s,'L',None],[pfx,s,k,None],i%cfg['stride']==0]for i,(s,_)in enumerate(assigned[j:j+d],j)]
   if p.exists():
    v=read(p);assert v['mode']==fh(X/(name+'.json'))and v['tasks']==work
    for r in v['refs']:assert fh(U/r[2])==r[3]
    continue
   assert left()>cfg['reserve'],('closeout',left())
   t1=time.monotonic();a=[None]*len(work);b=a.copy()
   jobs={pp.submit(matched,w):u for u,w in enumerate(work)}
   for f in as_completed(jobs):
    u=jobs[f];a[u]=f.result();b[u]=rp.submit(check,work[u],a[u])
   mid=time.monotonic();out=[f.result()for f in b]
   v=dict(pairs=[y[2]for y in out if y[2]],tasks=work,mode=fh(X/(name+'.json')),refs=[r for y in a for r in y[:2]],reads=[r for y in out for r in y[:2]],shadow=[y[2]for y in a],h=h,seconds=mid-t1,extra=time.monotonic()-mid)
   put(p,v);update(name,j+len(work),len(assigned),t,block=j//d,wall=time.monotonic()-t1)
def run(name):
 c=lock(name);n=c['n'];d=c['batch'];a=c['rotation']
 assert a%d==0 and not (X/(name+'-summary.json')).exists()
 assert c['pool']=='pilot'or(name=='confirm'and c['pool']=='final')
 for i in range(0,n,a):safety2.recycle(part,name,i,min(n,i+a))
if __name__=='__main__':
 with job():run(sys.argv[1])
