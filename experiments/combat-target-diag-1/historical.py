"""Read-only physical replay. Never feeds an old result to a new arm."""
from pobase import *
from oldcheck import donor2
import polab,poentry,poread,pocold,multiprocessing as mp,gc
def playback(seed,tape,at=0,only=False):
 job=polab.live.nv.fight_job(seed,[],dict(floor=0,enc='unused',boss=0,room='Elite'))
 job.update(target_tape=tape,at=at,only=only,por=PARENT,profile1=True,open=True,search=True)
 polab.pc={}
 x=polab.ww.lab.bridge.run(job,None,None,Counter())[0]
 assert x['steps']==len(tape) and x['world']==seed
 return x
def open_play(a,prefix):
 w=a['world'];t=w['tape'];r=playback(a['seed'],prefix+t,len(prefix))
 u={x['step']:x for x in r['trace']};assert len(u)==len(r['trace'])
 actions=[l for f in w['settled']for l in f['actions']]
 assert len(actions)==len(u)
 for i,v,s in actions:
  q=u[i]
  assert q['ix']==v==t[i] and q['menu'][v]==s and v!=q['mask']
  assert len(set(q['ids'][1]))==len(q['ids'][1])==len(q['b']['enemies'])
 for event in w['search_log']:
  q=u[event['step']];assert event['legal']==len(q['menu'])-int(q['mask']is not None)
  assert event['turn']==q['b']['round']
 if prefix:
  a0=w['audit_root_public']
  assert u[0]['b']==a0['board']and u[0]['menu']==a0['menu'] and u[0]['mask']==a0['masked']
 for f in w['settled']:
  j=f['entry_step']+len(prefix)
  rec=next(z for z in r['snap']if z[0]==j)
  assert rec[1][0]==f['enc']and rec[2]==f['entry']
 return r['trace']
def targets():
 rows=list(csv.DictReader((X/'audit-check/AP-replay-index.csv').read_text('utf-8-sig').splitlines()))
 q=[list(map(int,t['id'].split('.')))for t in rows if t['I']==t['II']and t['I_hp']!=t['II_hp']]
 boss=read(PD/'followthrough.json')['boss']['losses']
 r=[[b['i'],b['entry']] for b in boss]
 assert len(q)==29 and len(r)==6
 return q,r
def job(y):
 gc.disable()
 tag,i,parts=y;check(2e9)
 f=polab.base/f'{i}.gz'
 if f.exists():return [i,len(read(f)),bind(f,polab.base)]
 a=donor2(i)if tag!='AN'else None
 out=[]
 for k in (['I','II']if tag=='Delta'else ['Safe']):
  panel='AN'if tag=='AN'else 'AF'
  parent=prev(panel,i,k)
  if a:assert a['seed']==parent['seed']
  for j,x in enumerate(parent['entries']):
   if parts and j not in parts:continue
   w=x['world'];seed=x['seed']
   if a:
    b=poentry.encounter(a,j)
    assert b['expected']['before']==w['settled'][0]['before']
    pre=b['prefix'];assert len(pre)==x['offset']
   else:pre=[]
   u=open_play(x,pre)
   out.append(dict(arm=k,j=j,seed=seed,steps=u,offset=len(pre),tape=sig(w['tape'])))
   if tag=='sample':
    y=poentry.battle(b,PARENT)
    assert pocold.core(y)==pocold.core(x)
    poread.one(y,PARENT,len(pre),True)
    put(polab.base/f'smoke-{j}.gz',polab.encode(y),level=1)
 put(f,out,level=2)
 del a,out
 return [i,len(read(f)),bind(f,polab.base)]
def run(tag,build,workers='6'):
 path=Q/'old'/tag;w=int(workers)
 if tag=='Delta':
  q,r=targets();ids=sorted(set(i for i,j in q+r))
  tasks=[(tag,i,[j for u,j in q+r if u==i])for i in ids]
 elif tag=='sample':tasks=[(tag,0,[0,4])]
 else:tasks=[(tag,i,[])for i in range({'AN':256,'AF':384}[tag])]
 if path.exists():
  assert read(path/'build.json')['binary']==polab.engine(build)
 else:polab.prepare(path,build,tasks)
 prog=[];start=clock()
 with ProcessPoolExecutor(w,initializer=polab.boot,initargs=(path,mp.Value('i',0)))as pool:
  for row in pool.map(job,tasks):
   prog.append(row)
   if len(prog)%16==0:progress('historical',tag=tag,n=len(prog),total=len(tasks),time=clock()-start)
 print(now(),tag,len(prog),sum(x[1]for x in prog),round(clock()-start,2))
 put(path/'ok.json',prog)
