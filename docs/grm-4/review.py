from predict import *
from truth import oracle_native,oracle_synth
from pilot import peak
SAMPLE=[0,7,19,37,66,127,193,255]
def independent_native(tree,cmd):
 # Parse raw quadruples from a reverse-order run of the second executable; independently flatten the causal links.
 if len(tree)!=2:return dict(status='unresolved_legal')
 a,z=tree;start=z.index(-401,23)
 raw=np.array(z[23:start]).reshape(-1,4)
 shield,hp,block=a[5],a[4],a[2];mask=0
 events=[];rr=[];burn=finish=gain=-1
 for j,(_,t,slot,q)in enumerate(raw.tolist()):
  typ={4:BEGIN,5:END,1:BURN,2:HIT,3:WARD}[t]
  parent=0;src=1;recipient=0;bonus=0
  if t==1:
   burn=j;mask+=2**(slot-1);parent=finish if slot==1 else 0;recipient=slot
  if t==2:
   recipient=1;absorbed=min(shield,q);hp=max(hp-(q-absorbed),0);shield-=absorbed
   if j==gain+1 and a[9]and gain>=0:typ=SHOT;src=24;parent=gain
   elif cmd[1]>1 and burn>=0 and j==max(gain,burn)+1:typ=SHOT;src=23;parent=burn
   elif a[6]:bonus=20
  if t==3:
   block+=q
   if burn>=0 and j==burn+1 and a[8]:src=22;parent=burn;typ=GAIN;gain=j
   elif a[7]:bonus=21
  if t==4:q=a[3]-z[3];parent=-1
  if t==5:finish=j
  if bonus:rr.append([j,bonus,1])
  if src!=1:rr.append([parent,src,2 if src==22 else 3])
  events.append([typ,src,0,recipient,q,parent,bonus,z[3],block,hp,shield,73,mask,0])
 assert [block,hp,shield,mask]==[z[2],z[4],z[5],z[22]] and finish>0
 return dict(events=events,resp=rr,net=[a[4]-z[4],z[2]-a[2]],tail=[a[13]-z[13],z[14],z[19]],status='ok')
def independent_virtual(t,i,on):
 # Second reference from the template bits alone. No grammar or entity array.
 rng=random.Random(671103+i);_,mag,extra=[rng.randint(1,15)for _ in range(3)]
 b,hp,armor=rng.randrange(12),rng.randrange(2,66),rng.randrange(13)
 res=[2,b,hp,armor,73,0,0];resp=[];ledger=[]
 first=t%2;second=(t//2)%2
 def emit(k,s,o,z,q,p):ledger.append([k,s,o,z,q,p,0]+res.copy())
 emit(7,1,0,0,1,-1)
 # If both waves reach R2, count repeated activations only for persistent links
 for pulse in (0,1):
  if res[2]==0:break
  j=len(ledger);emit(5,1,0,0,1,0)
  if on and pulse*int(bool(t&4))==0:
   resp.append([j,31,8 if t&4 else 4])
   rank=3+i%4
   if t&4:res[6]|=1<<rank
   emit(6,31,first,first,1,j)
   if pulse==0 or t&8==0:
    shot=bool(t&16)
    resp.append([j+1,32,2+int(shot)+4*int(bool(t&8))])
    if t&8:res[6]|=2<<rank
    if shot:
     m=3-2*second;n=2+2*second
     res[m]-=mag;res[n]=max(0,res[n]+min(res[m],0));res[m]=max(res[m],0)
    else:res[1+second*2]+=mag
    emit(9 if shot else 3,32,second,second^int(shot),mag,j+1)
  if t&32 and res[2]:
   res[1]+=extra;resp.append([j,33,2]);emit(3,33,0,0,extra,j)
 emit(8,1,0,0,0,0)
 return dict(events=ledger,resp=resp,net=[hp-res[2],res[1]-b],tail=[0,int(res[2]>0),int(res[2]==0)],status='ok')
def same(s,z,api):
 h=rollout(s.shift(100),api)
 for e in h['events']:
  e[1]-=100
  if e[0]==BURN:e[3]-=100
  if e[6]:e[6]-=100
 for r in h['resp']:r[1]-=100
 return decision(h)==decision(z)
def controls(s,z,api,ct):
 ct['sample']+=1;ct['renumber']+=same(s,z,api)
 # additive irrelevant instance; compare with masks normalized to public ordering
 e=observer(78,HURT,ADD,1)
 add=rollout(replace(s,units=(*s.units,e)),api)
 ct['add_same']+=decision(add)==decision(z)
 remove=rollout(replace(s,units=tuple(v for v in s.units if v.slot not in (25,36))),api)
 ct['remove_same']+=decision(remove)==decision(z)
 for v in s.units:
  if v.slot not in (20,21,22,23,24,31,32,33)or not v.active:continue
  t,ph=v.grammar[3:5];own=v.owner^v.grammar[6]
  for k,ctx in [('eligible',(t,ph,own)),('wrong_owner',(t,ph,1-own)),('wrong_phase',(t,1-ph,own))]:
   ct[k+'_n']+=1;ct[k+'_fires']+=int(v.respond(api,ctx)>0)
def check():
 p=read('plan.json');assert all(fh(k)==h for k,h in p['inputs'].items())
 assert not set(map(tuple,p['main']))&oldpairs()and not set(PILOT)&set(groups())
 assert len(set(groups()))==104 and not set(SEEDS)&set(ENG)
 assert len({p['pool'][0],p['dev'][0],1898,6701})==4
 lock=read('prediction-lock.json');assert lock['lock']==fh('train-freeze.json') and fh('predict.py')==lock['file']
 with np.load(OUT/'train/pool.npz')as z:
  for key in ('train','dev'):
   seed,n=p['pool'if key=='train'else 'dev'];assert np.array_equal(z[key],dataset(n,seed))
 rows=[];model=Frozen(reverse=True);integers=[];inv=Counter();deck=set()
 model.prepare([real('S','TwinStrike',0,True)[0][0]])
 for k in reversed(range(104)):
  g,c=groups()[k];q=path(k);pairs,cmd=panel(g,c)
  model.prepare(itertools.chain.from_iterable(pairs[::-1]))
  assert enc([[s.packed()for s in pair]for pair in pairs])==enc(read(q/'inputs.gz'))
  assert len({sig([s.packed()for s in pair])for pair in pairs})==256
  raw=native(cmd[::-1],0)[::-1]if cmd else [];assert [cmd,raw]==read(q/'raw.gz')
  y=read(q/'truth.gz');x=read(q/'pred.gz');r=read(q/'route.gz')
  ct=Counter();ok=np.zeros((256,7,2),bool);matched=np.zeros((256,7),bool)
  for i in reversed(range(256)):
   for on,s in enumerate(pairs[i]):
    j=i*2+on
    ref=independent_native(raw[j],cmd[j])if cmd else independent_virtual(c,i,on)
    assert y[i][on]==ref,(k,i,on,y[i][on],ref)
    order=sorted(v.slot for v in s.units)
    for b,api in enumerate(model.apis):
     z=rollout(s,api);assert z==row(x[i],b)[on]
     if i in SAMPLE:controls(s,z,api,inv)
     for ix,topic,ph,slots in z['casts']:
      assert sorted(slot for slot,op in slots)==order
      ct['candidates']+=len(slots);ct['windows']+=1
     if z['status']=='ok':
      assert sum(e[0]==END for e in z['events'])==1
      assert all(min(e[7:])>=0 for e in z['events'])
     ct[z['status']]+=1
     ok[i,b,on]=all(ref.get(key)==z[key]for key in ('net','events','tail','status','resp'))and ref['status']=='ok'
     if k<32:
      zz=rollout(s,api,'route');assert zz==row(r[i],b)[on]
      hit=all(ref.get(key)==zz[key]for key in ('net','events','tail','status','resp'))and ref['status']=='ok'
      matched[i,b]=hit if on==0 else matched[i,b]and hit
  rows.append(dict(group=k,actor=c,roots=len(x),paired=int(ok.all(-1).sum()),route=int(matched.sum())if k<32 else None,peakRAM=peak(),**ct))
  integers.append(ok.all(-1));guard()
  if k%10==0:print(now(),k,ct,flush=True)
 assert fh(OUT/'train/cache.npz')==lock['cache']
 with np.load(OUT/'train/cache.npz')as z:
  for k,outs,probs in zip(z['keys'].tolist(),z['best'].tolist(),z['probs']):
   key=(tuple(k[:8]),*k[8:]);assert tuple(outs)==model.best[key]
   p=model.prob[key]
   assert np.max(abs(p-probs[:,:p.shape[1]]))<1e-10
 tab('review',rows[::-1]);savearr(OUT/'verified.npz',paired=np.array(integers[::-1]))
 put('invariance.json',inv)
 print(inv,now())
if __name__=='__main__':
 with job('review'):check()
