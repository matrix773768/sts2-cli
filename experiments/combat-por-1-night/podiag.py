"""Exact live-root diagnostics. Real execution stays on the original solver.
An optional observer sees private copies only to disprove equivalence after blinded moves.
All teacher evaluation of shadow menus occurs after the full real game and its FULL proof.
"""
from pobase import *
import polab,porows,multiprocessing as mp
def root_rows(payload):
 w=payload['world'];p=w['por'];slots={s['step']:s for s in w['ov_fights']}
 m=[];teacher=[];d=0
 for u,r,public,(deck,options) in zip(w['search_log'],p['roots'],p['public'],p['twins'],strict=True):
  seed=payload['seed'];step=u['step']
  f=slots[r[0][1]];act=f['entry']['act'];room=f['room']
  assert step==public['step']==r[0][0]
  live=polab.live
  name=('B40'if act==1 else live.W)if room in ('Elite','Boss')else'JB'
  lane=live.nv.LAB.lanes[name]
  menus=[u['options']]+[v['choices']for v in options]
  # Do not infer an exact C answer from a terminal with different HP.
  ratings=[];elapsed=[]
  for group in menus:
   if not group:ratings.append([]);elapsed.append(0);continue
   start=time.perf_counter_ns()
   ratings.append(lane.score(dict(c_menu=group,deck=deck))[1])
   elapsed.append(time.perf_counter_ns()-start)
  if 'scores'in u:assert max(abs(x-y)for x,y in zip(ratings[0],u['scores'],strict=True))<.0002
  teacher.append(ratings)
  original={sig(e['end'])for e in menus[0]}
  best=max(ratings[0],default=None)
  optima={sig(q['end'])for q,h in zip(menus[0],ratings[0])if h>=best-.0002}
  preferred={tuple(q['actions'])for q,h in zip(menus[0],ratings[0])if h>=best-.0002}
  for j,(menu,values)in enumerate(zip(menus,ratings)):
   row=options[j-1]if j else u
   stats=row['stats'];tt=row['times']if j else r[1]
   actual={sig(q['end'])for q in menu};actions={tuple(q['actions'])for q in menu}
   top=max(values,default=None)
   both=best!=None and top!=None
   gained=[k for k,q in enumerate(menu)if sig(q['end'])not in original]
   m.append(dict(seed=seed,step=step,entry=f['step'],act=act,room=room,enc=f['enc'],turn=u['turn'],
      targets=sum(e['hp']>0 for e in public['board']['enemies']),potions=len(public['board']['potions']),pending=u['pending_root'],
      label=('L96'if not j else {0:'R0_',2:'DP',5:'Aim',6:'Focus'}[row['variant']]+str(row['cap'])),
      teacher_ns=elapsed[j],fullwin=sum(bool(c['end'].get('terminal')and c['end']['hp']>0)for c in menu),generation=row['generation_ns'],root=row.get('root_ns',0),
      solve=sum(a[4]for a in row['calls'])if j else 0,copy=tt[1],transition=tt[2],actor=r[2][1]if not j else 0,
      encode=r[2][2]if not j else 0,forward=r[2][3]if not j else 0,
      ref_reach=stats['has_reference'],pending_visits=stats['pending_visits'],tries=stats['attempts'],timeCap=row.get('cap',96),opens=stats['root_tried'],
      count=len(menu),unique=len(actual),novel=len(actual-original),best=best,top=top,paired=both,unpriced=not values,
      best_found=int(bool(optima&actual)),path_found=int(bool(preferred&actions)),old_missing=int(not ratings[0]),
      better=int(both and top>best+.01),worse=int(both and top<best-.01),
      better_new=int(both and any(values[k]>best+.01 for k in gained)),diff=top-best if both else None,
      first=menu[values.index(top)]['actions'][0] if values else None,
      cap=stats['steps'],bad=stats['invalid'],barriers=stats['chance'],dupes=stats['duplicates']))
 return m,teacher
def measure(args):
 seed,mode=args;path=polab.base
 cfg=dict(mode=0,trace=True,observe=mode=='observe',twin=mode in ('twin','target'),guard=mode=='target')
 start=clock();a=polab.full(seed,cfg)
 dur=clock()-start
 if mode=='target':
  import poeval
  ref=poeval.source('factor','L',seed)
 else:ref=read(Q/'smoke/official'/f'{seed}-x.gz')
 assert porows.semantic(a)==porows.semantic(ref)
 p=a['world']['por'];rows=[];teacher=[]
 if mode in ('twin','target'):
  rows,teacher=root_rows(a)
 else:
  audit,tail=p['poraudit']
  assert [v[0]for v in audit]==[l['step']for l in a['world']['search_log']]
  tall=Counter(tail)
  for i,x in audit:tall.update(x)
  assert tall['visited']==a['result']['search_steps'] and tall['calls']==sum(v[1]for v in p['paid'][3:5])
  rows=[dict(seed=seed,**tall)]
 f=path/f'{seed}.gz'
 put(f,polab.encode(dict(a=a,judge=teacher)),level=1)
 return dict(seed=seed,wall=dur,artifact=bind(f,path)),rows
def run(tag,build,mode,n='8'):
 assert tag.isalnum()and mode in ('twin','observe','target')
 path=Q/'diag'/tag
 seeds=[r['seed']for r in read(Q/'smoke/official/done.json')][:int(n)]
 if mode=='target':
  roster=read(Q/'plans/factor.json')['seeds'][:int(n)]
  data=read(Q/'runs/factor/data.gz')
  seeds=[s for s in roster if any(v['seed']==s and v['arm']=='L'and v['ok']for v in data)]
  assert len(seeds)==len(roster)
 polab.prepare(path,build,dict(seeds=seeds,mode=mode))
 progress('diagnostic',tag=tag,method=mode)
 slots=mp.Value('i',0)
 out=[];rows=[]
 with ProcessPoolExecutor(3,initializer=polab.boot,initargs=(path,slots))as pool:
  for info,v in pool.map(measure,[(s,mode)for s in seeds]):
   rows.extend(v);out.append(info)
 table(X/'tables'/(tag+'.csv'),rows);put(path/'rows.gz',rows)
 put(path/'done.json',out)
 print(now(),len(rows),len(out))
