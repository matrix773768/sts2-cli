from domain import *
class Failure(Exception):pass
def checked(z):
 if not math.isfinite(z):raise Failure('nonfinite')
 if int(z)!=z or not 0<=z<=999:raise Failure('range')
 return z
def mass(p):
 if not np.isfinite(p).all():raise Failure('nonfinite')
 if p.sum()==0:raise Failure('zero_mass')
 if min(p)<0 or abs(p.sum()-1)>1e-10:raise Failure('mass')
# Integer ledger: type, source slot, owner, target (0/1 or exhausted card slot), quantity,
# parent, premodifier slot, energy, player block, enemy hp, enemy block, player hp, exhausted mask, charge mask consumed.
def rollout(scene,api,mode='all',oracle=None):
 s=scene;entries=sorted(s.units,key=lambda v:v.order)
 units={v.slot:v for v in entries};by={v.slot:v.order for v in entries}
 assert len(units)==len(entries)
 a=s.actor;hand=s.hand
 state=[s.energy,s.block,s.hp,s.shield,73,0,0]
 log=[];casts=[];replies=[];peak=0;act=-1;status='ok';draw=discard=0
 def alive():return state[2]>0 and state[4]>0
 def event(t,src,team,target,value,parent,depth=0):
  nonlocal peak
  if depth>=10:raise Failure('loop')
  if len(log)>=64:raise Failure('overflow')
  peak=max(peak,depth);ix=len(log);mod=0;checked(value)
  def publish(topic,ph):
   # receiver graph prefilter for route ablation only
   chosen=[]
   for v in entries:
    slot=v.slot
    if mode=='route' and (v.grammar[3]!=topic or v.owner!=team or v.grammar[4]!=ph):continue
    w=units[slot]
    req=(topic,ph,team)
    ans=oracle(w,req)if mode=='responses'else w.respond(api,req)
    if ans is None or not 0<=ans<=8:raise Failure('unsupported')
    chosen.append([slot,ans])
   casts.append([ix,topic,ph,chosen])
   return chosen
  if t in (HIT,WARD):
   for slot,r in publish(t,0):
    if not r:continue
    v=units[slot]
    if r!=ADD or mod or v.level<=0:raise Failure('invalid_pre')
    mod=slot;value+=v.level;replies.append([ix,slot,r])
  if t in (HIT,SHOT):
   h,b=(2,3)if target else (4,1)
   loss=max(0,value-state[b]);state[b]=max(0,state[b]-value);state[h]=max(0,state[h]-loss)
  elif t in (WARD,GAIN):
   j=3 if target else 1;state[j]=min(999,state[j]+value)
  elif t==BURN:
   bit=1<<((a,*hand).index(target))
   if bit&state[5]:raise Failure('double')
   state[5]|=bit
  elif t==BEGIN:state[0]-=value
  elif t not in (PULSE,ECHO,END):raise Failure('unsupported')
  checked(value);log.append([t,src,team,target,value,parent,mod,*state])
  if t==END and not alive():return
  if t in (BEGIN,END,BURN,WARD,GAIN,PULSE,ECHO,SHOT):
   # A captured event opens one window. Resolve each emitted child synchronously before the next.
   topic=GAIN if t==WARD else t
   chosen=publish(topic,1)
   for slot,r in chosen:
    if not alive():break
    if not r:continue
    v=units[slot];op=(r-1)%4+1
    if op==ADD or v.level<=0:raise Failure('invalid_post')
    if r>4:
     if not v.charges:raise Failure('spent')
     units[slot]=v.update(charges=v.charges-1)
     state[6]|=1<<entries.index(v)
    replies.append([ix,slot,r])
    event([0,0,GAIN,SHOT,ECHO][op],slot,v.owner,v.owner^int(op==FIRE),v.level,ix,depth+1)
 try:
  if not alive()or s.energy<s.cost or a not in units:raise Failure('NA')
  actor=units[a]
  if s.skills>3 or len(hand)>3:raise Failure('range')
  act=oracle(actor,s.skills)if mode=='actor'else actor.act(api,s.skills)
  if act is None:raise Failure('NA')
  if not 0<=act<20:raise Failure('range')
  p,ex=divmod(act,2)
  if p==6:raise Failure('unsupported')
  event(BEGIN,a,0,0,s.cost,-1)
  if p==8:
   for slot in hand:
    if alive():event(BURN,a,0,slot,1,0)
   p=len(hand)
  for _ in range(p if p<=5 else 2 if p==9 else 1):
   if not alive():break
   event(WARD if p==7 else PULSE if p==9 else HIT,a,0,int(p<=5),s.magnitude,0)
  if alive():draw=s.draw
  event(END,a,0,0,0,0)
  if alive():
   if ex:event(BURN,a,0,a,1,len(log)-1)
   else:discard=1
  if min(state)<0:raise Failure('negative')
 except Failure as e:status=str(e)
 return dict(act=act,events=log,casts=casts,resp=replies,net=[s.hp-state[2],state[1]-s.block],tail=[draw,discard,int(not alive())],status=status,peak=peak)
def decision(z):return [z[k]for k in ('act','events','resp','net','tail','status')]
def committee(scene_pair,apis,mode='all',oracle=None):
 # empirical distribution on whole frozen hypotheses, no product of two marginals
 return [[rollout(s,api,mode,oracle)for s in scene_pair]for api in apis]
def bounded(pair,api,cap=8,eps=1e-12):
 # Optional independent per-query categorical posterior, tied across all occurrences and both sides.
 # Disjoint terminal leaves and an explicit unresolved prefix frontier, no answer access.
 import heapq
 class Need(Exception):pass
 class Ordered:
  def choose(self,key):
   if key not in choices:raise Need(key)
   return choices[key]
  def act(self,g,n):return self.choose((g,-1,0,0,1,1,n))
  def respond(self,g,*args):return self.choose((g,*args,0))
 q=[(-1.,0,{})];seq=complete=0;paths=[];maxq=0;rest=0.;invalid=0.
 while q and complete<cap:
  neg,_,choices=heapq.heappop(q)
  if -neg<eps or seq>20000:rest-=neg;break
  try:
   path=[rollout(s,Ordered())for s in pair];complete+=1
   if any(r['status']!='ok' for r in path):invalid-=neg
   else:paths.append([-neg,[z['net'][1]for z in path]])
  except Need as e:
   key=e.args[0];probs=api.cache.prob[key][api.i];mass(probs)
   for i,p in enumerate(probs):
    if not p:continue
    seq+=1;heapq.heappush(q,(neg*float(p),seq,{**choices,key:i}))
   maxq=max(maxq,len(q))
 rest+=sum(-a for a,_,_ in q)
 keep=sum(a for a,_ in paths)
 assert abs(keep+invalid+rest-1)<1e-9
 low=sum(a for a,(l,r)in paths if l<8<=r)
 return dict(valid=keep,invalid=invalid,unexpanded=rest,lower=low,upper=min(1.,low+rest+invalid),peak=maxq,leaves=complete)
