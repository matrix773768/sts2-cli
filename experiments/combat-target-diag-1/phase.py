"""Mechanism panels read physical events only. Recovery and offensive deltas are measured, not inferred AI intent."""
from pobase import *
import tgprice,tgmetrics as m,tgcase,tgpanel as p,statistics
avg=statistics.fmean
def firstdown(t):
 return next((r['step']for r in t if any(z[0]==5 and z[1] in r['ids'][1]for z in r['effects'])),None)
def mill(w):
 t=w['tg'];r=t[0];living=r['ids'][1]
 root=dict(at=0,enc='DECIMILLIPEDE_ELITE',turn=r['b']['round'],goal=living[0],alive=living,public=sig([r['b'],r['ids'],r['menu'],r['mask']]))
 a=tgcase.audit(w,root,[r['ix']])
 return dict(phase=a['phase'],hp=a['hp'],win=a['win'],loss=a['gross'],count=a['revivals'],healed=a['segmentHp'],down=a['deaths'][:1],up=a['rise'][:1])
def board(r):
 return {i:[q['kind'],q['intent'],q['hp'],next((z[-1]for z in r['ai']if z[0] in q['kind']),None)] for i,q in zip(r['ids'][1],r['b']['enemies'])}
def queens(x,a,raw):
 t=raw['world']['tg'];at=x['at'];goal=x['goal']
 targets=board(t[at]);queen=next((i for i,b in targets.items()if 'Queen' in b[0]),None)
 if not queen:raise ValueError('Queen not in this window')
 q=next((d for d in a['deaths']if d['uid']==goal),None)
 step=q['step']if q else None;now=board(t[step]) if q else None
 after=board(t[step+1])if q and step+1<len(t)else {}
 def label(bt):return bt[queen][-1]if queen in bt else None
 phase='none'if not q else 'enemy'if not q['player']else 'end/passive'if q['action']=='EndTurn'else 'player'
 acts=[r[3]for r in a['moves']if r[2]==queen]
 # Compare HP at closure of the same player's turn only. No attribution to one damage source.
 nextStep=next((v for v in t[at:]if v['b']['round']>x['turn']),None)
 endhp=board(nextStep)[queen][2]if nextStep and queen in board(nextStep)else None
 return dict(queen=queen,torch=goal,turn=x['turn'],pre=label(targets),death=step,phase=phase,before=label(now or {}),after=label(after),actions=acts,damage=sum(h[-1]for h in a['moves']if h[2]==queen),
  torchLoss=a['goalDamage'],queenDown=any(k['uid']==queen for k in a['deaths']),queenNet=targets[queen][2]-endhp if endhp!=None else None,
  instant=bool(q and label(now)=='BURN_BRIGHT_FOR_ME_MOVE'and label(after)=='ENRAGE_MOVE'),hp=a['hp'],win=a['win'])
def crab(x,a,b):
 rows=[]
 for k,g in zip(('split','focus'),[a,b]):
  moves=[z for z in g['moves']if z[1]==0]
  sides=g['facing']
  sides0=[s[2:4]for s in sides if not s[1]]
  rows.append(dict(role=k,rot=sum(u!=v and v!=-1 for u,v in sides0),faced=[h[4]for h in moves],strikes=[(h[2],h[3],h[-1])for h in moves],
     direct=g['firstLoss'],roundLoss=g['loss0'],hp=g['hp'],win=g['win'],first=g['first'],turns=sides0))
 return dict(seed=x['seed'],i=x['i'],j=x['j'],at=x['at'],sameOrder=a['line']==b['line'],sameEnemyPlan=[z[:2]for z in rows[0]['strikes']]==[z[:2]for z in rows[1]['strikes']],
  differentFacing=rows[0]['faced']!=rows[1]['faced'],deltaDamage=rows[0]['direct']-rows[1]['direct'],deltaHP=a['hp']-b['hp'],observations=rows)
def run(*args):
 population=[];panels=[];queensOut=[];crabs=[];branches=[];bid=[];h=Counter()
 for tag in ['pilot','extra','mechanisms']:
  for r in read(Q/'read'/f'{tag}.gz'):
   if r['arm']!='P'or r['enc']!='DECIMILLIPEDE_ELITE':continue
   i=r['i'];j=r['j'];d=read(p.getfile(tag,i,j,'P'))
   population.append(dict(tag=tag,i=i,j=j,s=d['seed'],**mill(d['record']['world'])))
 for tag in args:
  roots,groups=tgprice.arenas(tag);cache={}
  for (n,l),v in groups.items():
   x=roots[n];enc=x['enc'];seed=x['seed']
   if n not in cache:
    w=read(p.getfile(x['tag'],x['i'],x['j'],'P'))['record']['world']
    cache[n]=firstdown(w['tg'][:x['at']])
   if enc=='KAISER_CRAB_BOSS'and 'split'in v and 'focus'in v:
    a,b=(v['pureS'],v['pureF'])if 'pureS'in v else (v['split'],v['focus'])
    crabs.append(dict(panel=tag,n=n,l=l,**crab(x,a,b)))
   if not x['timing']:continue
   a=v['wait'];b=v['kill'];assert a['ok']and b['ok']
   p0=dict(panel=tag,n=n,l=l,seed=seed,turn=x['turn'],prior=cache[n]!=None,pure=a['line']==b['line'],win=a['win']-b['win'],hp=a['hp']-b['hp'],loss=a['loss0']-b['loss0'])
   if enc=='DECIMILLIPEDE_ELITE':
    left,right=[mill(read(resolve(g['raw'],Q/'paired'/tag))['record']['world']) for g in [a,b]]
    panels.append(dict(**p0,wait=left,kill=right,cleared=int(left['phase']in ('beforeRise','sameTurn'))-int(right['phase']in ('beforeRise','sameTurn'))))
   if enc=='QUEEN_BOSS':
    u,z=[queens(x,o,read(resolve(o['raw'],Q/'paired'/tag))['record'])for o in [a,b]]
    treatment='observable instant switch'if z['instant']else 'action sequence differs'if z['actions'][:min(len(z['actions']),len(u['actions']))]!=u['actions'][:min(len(z['actions']),len(u['actions']))]else 'no witnessed action difference'
    queensOut.append(dict(**p0,wait=u,kill=z,label=treatment))
   branches.append(dict(**p0,enc=enc,killedLater=a['eventual'],wonDelayed=a['win'],wonImmediate=b['win'],
      seenP=x['defeatDelay'],seenKillP='P'in x['proposed']['kill']['seen'],expressible1=all(x['proposed'][k]['changes']<=1 for k in ['wait','kill'])))
 if (Q/'trials/third/done.json').exists():
  for i,j,k,seed,status,ref in read(Q/'trials/third/done.json'):
   raw=read(resolve(ref,Q/'trials/third'))['record'];w=raw['world'];f=w['settled'][0]
   first=next((m.action(r) for r in w['tg']if m.action(r)['kind']=='ordinary'),{})
   q=w['tg'][0];names={str(n):e['kind']for n,e in zip(q['ids'][1],q['b']['enemies'])}
   d=next((b for z in w['tg']for b in z['effects']if b[0]==5),None)
   tpl=read(X/'third-builds.json')[i]
   bid.append(dict(i=i,s=seed,entry=j,enc=f['enc'],arm=k,deck=tpl['deck'][:13],cards=tpl['n'],hp0=f['entry'],win=int(f['win']),hp=f['hp'],drinks=f['potions'],
    first=names.get(first.get('target')),firstKill=names.get(str(d[1]))if d else None,targets=len(q['ids'][1]),steps=w['steps']))
 if bid:table(X/'tables/transfer.csv',bid)
 content=dict(millOpen=population,mill=panels,crab=crabs,queen=queensOut,timing=branches)
 put(X/'tables/events.gz',content)
 print(now(),{k:len(v)for k,v in content.items()},Counter(r['phase']for r in population),Counter(r['label']for r in queensOut))
