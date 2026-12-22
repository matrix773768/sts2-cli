"""Only fill absent *menus*, before looking at any outcomes. Never replace a started comparison."""
from brbase import *
def roster():
 used={r['seed']for z in unbind(lock('allocation')['pool']).values()for r in z}
 d=unbind(lock('history')['old'])
 assert all(x['seed']in used for x in d['roots']if x['eligible'])
 pick=[r for r in d['pool']if r['block']>=3584 and r['seed']not in used]
 rng('spare-parents').shuffle(pick)
 p=U/'preallocated.gz';put(p,{k:[dict(r,parent='V',section=k,old=None)for r in pick[i*512:i*512+512]]for i,k in enumerate(['fit','discovery','development'])})
 tag('spares',dict(split=fh(U/'split.gz'),pool=bind(p),trigger='no qualifying decision before any branch, never terminal status or downstream outcome',reserved=512,time=now()))
def fill(k,initial):
 from brdata import choose_parent
 x=initial[:];skip=[]
 spare=iter(unbind(lock('spares')['pool'])[k])
 for i,r in enumerate(x):
  while 'blocked'in r:
   skip.append([i,r]);r=choose_parent(next(spare))
  x[i]=r
 put(U/f'design/{k}Absent.gz',skip)
 return x
def extra():
 from brdata import rows,pack,slot
 from brplay import produce
 k='discovery';r=rows(k)
 a=fill(k,r)
 more=[dict(u,section='spare')for v,u in zip(r,a)if 'blocked'in v]
 put(U/'design/spare.gz',more)
 jobs=[[f'branch/spare/{i}',u['seed'],'L',[u['step'],i,u['query']]]for u in more for i in range(4)if i!=u['base']]
 produce('sparebranches',jobs,workers=2)
 masks=[pack(('spare',i,v))for i,v in enumerate(more)]
 put(U/'data/spare.json',dict(rows=len(more),ok=sum(map(all,masks)),hashes=[fh(slot('spare',i))for i in range(len(more))]))
 print(len(more))
if __name__=='__main__':
 with job():
  if sys.argv[1]=='setup':roster()
  else:extra()
