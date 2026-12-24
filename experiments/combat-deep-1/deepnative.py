"""Confidential physical prefix broker and a separate W-safe process for D2 continuations."""
from pobase import *
import polab,poentry,poextra,popack,types,copy,inspect,atexit
def replace_closure(fn,key,value):
 cells=list(fn.__closure__)
 cells[fn.__code__.co_freevars.index(key)]=(lambda:value).__closure__[0]
 return types.FunctionType(fn.__code__,fn.__globals__,fn.__name__,fn.__defaults__,tuple(cells))
def install(live,old,job,cfg,host,args):
 # old is live_co.bridge with the original interactive native method. Keep
 # its H/F capture and change just the physical worker for the child stream.
 global co_bridge
 co_bridge=old
 if not cfg.get('live'):return args,None
 from deepplan import Session
 s=Session(job,cfg,host)
 score,more,clocks=args
 def intercept(q):
  if 'deep_open'in q:return s.offer(q['deep_open'])
  return more(q)
 job.update(deep_live=True,deep_budget=cfg['limit'])
 return (score,intercept,clocks),s
def setup_side():
 global side,inner
 if 'side'in globals():return
 lab=polab.live.nv.LAB
 def find(x):
  if not isinstance(x,types.FunctionType):return
  if 'original'in x.__code__.co_freevars and 'live_co' in x.__code__.co_filename:return x
  for v in (x.__closure__ or ()):
   if isinstance(v.cell_contents,types.FunctionType) and v.cell_contents is not x:
    u=find(v.cell_contents)
    if u:return u
 proto=find(co_bridge)
 assert proto,(co_bridge,co_bridge.__code__.co_freevars,inspect.getsource(co_bridge)[:520])
 side=type(lab.bridge)(lab.bridge.exe)
 inner=replace_closure(proto,'original',side.run)
 import multiprocessing.util
 multiprocessing.util.Finalize(side,side.close,exitpriority=5)
def primed():
 live=polab.live
 live.paired.select(live.W);lab=live.nv.LAB
 lab.co=('RL',192,live.TAG);lab.arm='L';lab.extract={};lab.od_inputs=[];lab.od_cost=0
 assert lab.version==live.W and lab.treatment
def job0(seed,prefix,enc,act):
 return dict(polab.live.nv.fight_job(seed,prefix,enc),act=act,task='A',por_entry=True,
   act2_run=True,act2_chance=True,record=True,extended=True,audit_root_public=True,
   ov_record=True,outer_query=dict(tp8_natural=True,prefix=prefix))
def path(z,w):
 ix=z.get('deep_pick',z.get('chance_override',z.get('chosen')))
 return [w['tape'][z['step']]]if ix is None else z['options'][ix]['actions']
def proofkey():
 import native22
 lab=polab.live.nv.LAB
 f=resolve(read(TARGET/'build/key2/meta.json')['binary'],A)
 assert fh(f)=='b1885a8a8cc8218d43ce1a158b12cde97118d7d2d4be33ead3dbad341690a802'
 assert lab.audit.proof is lab.proof
 for name in ['proof','act_proof','boundary_proof']:
  channel=getattr(lab,name)
  assert channel.proc is None
  if name=='boundary_proof':
   channel.close();lab.boundary_proof=channel=native22.Proof(f,False)
  channel.exe=f
  def validate(jobs,call=channel.check):
   cfg=polab.pc
   assert cfg.get('tx_key')is not None
   return call([dict(job,tx_at=cfg['tx_at']+cfg['tx_offset'],tx_key=cfg['tx_key'])for job in jobs])
  channel.check=validate
def startup(p,slots,verifykey=False):
 polab.boot(p,slots)
 import deepnative,deepwidth
 deepnative.co_bridge=inspect.getclosurevars(polab.ww.lab.bridge.run).nonlocals['old']
 arena=polab.live.arena;cost=arena.cpu
 def metered():
  return cost()+(arena.own_account(side.proc._handle)[0]if 'side'in globals()and side.proc else 0)
 arena.cpu=metered
 if verifykey:proofkey()
def coord(*a):
 return int(sig(['DEEP1',ZIPHASH,*a])[:15],16)
def one_cell(b,tape,act,key,inner_id,depth,J,alternate=False):
 setup_side()
 live=polab.live;lab=live.nv.LAB
 assert lab.treatment and lab.co==('RL',192,live.TAG) and lab.version==live.W
 # Never use the private seed/condition index for internal B, C, D quote selection.
 clone=copy.copy(lab)
 clone.active_queries=Counter();clone.lane_features=Counter();clone.calls=Counter()
 cfg=dict(PARENT,alternate=alternate)
 q=job0(inner_id,b['prefix'],b,b['act']);del q['prefix']
 clocks0={k:l.clock for k,l in lab.lanes.items() if hasattr(l,'clock')}
 exchange=clone.begin_exchange(q,'B2-NBC')
 try:
  req,score,extra,counts=next(exchange)
  del req['outer_query'];req.update(por=cfg,prefix=b['prefix'],audit_force=tape+act,
    resalt_at=len(tape),resalt_key=key,deep_rounds=depth,deep_segments=J)
  host,args=poextra.attach(live,req,cfg,(score,extra,counts))
  pack=popack.Batches(live,cfg)
  req['seed']=b['seed']
  start=clock()
  w,menus,_=inner(req,*pack.wrap(*args))
  assert host.offer is None
  state=exchange.gi_frame.f_locals
  assert not state['awaiting'] and state['offer_state']is None
  bc=[state[f'{k}_receipts']for k in 'bc']
  it=iter(menus)
  for z in w['search_log']:
   if z['count']>=2:
    opts,ix,scores=next(it);assert z['options']==opts
    z['scores']=scores
  assert next(it,None)is None
  w['por']['additional']=host.records
  w['traces']=[*bc,host.records]
  w['latency']=clock()-start
  return w
 finally:
  exchange.close()
  for k,a in clocks0.items():lab.lanes[k].clock=a
def key_at_point(b,at):
 return {k:b[k]for k in ('seed','prefix','act','enc','room','floor','boss')}|dict(at=at)
def branch(w,j):
 t=w['search_log'][j]
 return [t['step'],path(t,w),t['count'],t.get('chosen'),t.get('score_only'),t.get('chance_override')]
def check_cell(w,seq,at,kid,obs,depth):
 import poread
 z=w['por'];dd=w['depth'];s=w['status']
 assert z['counts']==[0,0] and z['cap']==192 and not w['profile1']['actor_calls']
 assert not any(x[2] or x[3]for x in z['paid'][1:])
 if s=='ConditionalPublicMismatch':return None
 assert dd['root']==obs and w['tape'][:len(seq)]==seq[:len(w['tape'])]
 assert len(dd['obs'])==len(w['tape'])-at and dd['obs'][0]==obs
 qty=Counter()
 for r,t in zip(z['roots'],w['search_log'],strict=True):
  j=t['step'];assert j>=len(seq)and 0<t['stats']['steps']<=192
  assert not t['stats']['invalid'] and r[0][0]==j
  p=path(t,w);assert w['tape'][j:j+len(p)]==p[:len(w['tape'])-j]
  if 'co'in t:assert t['co']['limit']==192 and not t['co']['actor']and not any(t['co']['calls'])
  qty['segments']+=1;qty['moves']+=t['stats']['steps'];qty['generation_ns']+=t['generation_ns']
  qty['candidates']+=t['count']
 assert len({a[0]for a in dd['cs']})<=len(dd['cs'])
 for j,b in dd['cs']:assert j>=at and b['phase']=='PlayerTurnStart'
 events=[]
 for i,lane in enumerate(w['traces']):
  for u in lane:
   tag=['actual-intervention','rep18-chance2-online-C','rep18-chance2-por-contest-v1'if 'option'in u else 'rep18-chance2-por-open-v1'][i]
   keys=[poread.sample(kid,w['shift']+u['step'],tag,h)for h in (0,1)]
   assert len(set(keys))==2
   samples=u['samples']if i!=2 else [s for g in u['samples']for s in g]
   assert len(samples)%2==0
   for h,x in enumerate(samples):
    assert x['key']==keys[h%2] and x['search']==0
    if not x.get('failure'):
     assert x['actions'] and x['physical']==len(x['actions'])
     if x['status']=='FirstC':assert x['first_c']['board']['phase']=='PlayerTurnStart'
     else:assert x['terminal']['hp']==x['quote']
    else:qty['rejected']+=1
   qty['BCD'[i]]+=len(samples)
   events.append([i,u['step'],keys,u['chosen'],[x.get('quote')for x in samples]])
 qty['physical']=w['steps']-at;qty['prefix']=w['profile1'].get('prefix_ns',0)
 proof=dict(status=s,charge=dict(qty),tape=w['tape'][at:],lanes=events,
   plan=[branch(w,i)for i in range(len(w['search_log']))],cs=[[j,sig(b)]for j,b in dd['cs']],elapsed=w['latency'])
 if s in ('DeepLimit','Truncated'):return proof,None
 assert s in ('DeepLeaf','Death','BattleVictory','Boss1Clear','Boss2Clear'),s
 if s!='DeepLeaf':
  f,=w['settled'];assert f['win']==bool(f['hp'])==(s!='Death')
  proof.update(win=f['win'],hp=f['hp'],after=f['after'],potions=f['potions'])
 else:assert len(dd['cs'])>=depth
 ends=[b for j,b in dd['cs'][:depth]]
 return proof,ends
