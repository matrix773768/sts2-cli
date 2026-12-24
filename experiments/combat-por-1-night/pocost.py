"""Post-reveal cost localization on *development only*. No native action is chosen or executed.
Reconstruct the Fast1 compact request from the budget-matched shadow evidence. Time from
decode through vanilla C and scatter, including full-key construction. Do not claim deployment
parity from matching scalar argmax. Hard-room near ranking also needs the hidden rows.
"""
from pobase import *
import polab,numpy as np
def wire(menu,deck):
 table=[];idx={}
 def ref(c):
  b=orjson.dumps(c,option=orjson.OPT_SORT_KEYS)
  if b not in idx:idx[b]=len(table);table.append(c)
  return idx[b]
 def board(e):
  if e.get('terminal'):return e
  d=e.copy()
  for k in ('hand','discard','exhaust','play','top','bottom'):d[k]=[ref(z)for z in e[k]]
  d['bag']=[[ref(y),n]for y,n in e['bag']]
  return d
 slots=[dict(t,end=board(t['end']))for t in menu]
 return orjson.dumps(dict(c_menu=slots,fast1_cards=table,deck=deck))
def grade(b,lane,compress,cache):
 from row_fast import host_cards
 from pipeline import selected
 cache.clear()
 t=time.perf_counter_ns()
 d=orjson.loads(b);prior=d['c_menu'];mask=None;ti=0
 if compress:
  j=time.perf_counter_ns()
  ids={};indices=[];items=[]
  for x in prior:
   v=orjson.dumps(x['end'])
   hit=ids.get(v)
   if hit is None:
    hit=ids[v]=len(items);items.append(x)
   indices.append(hit)
  if len(items)!=len(prior):
   d['c_menu']=items;mask=indices
  ti=time.perf_counter_ns()-j
 host_cards(d)
 k,values=lane.score(d)
 if mask is not None:
  values=[values[i]for i in mask]
  k=selected(values,[x['end']for x in prior])
 elapsed=time.perf_counter_ns()-t
 hidden=cache[0]if cache else None
 assert len(cache)<=1
 hs=sum(not v['end'].get('terminal')for v in d['c_menu'])
 if hidden is not None:
  assert len(hidden)==hs
  if mask is not None:
   mapping={};r=0
   for j,it in enumerate(d['c_menu']):
    if not it['end'].get('terminal'):mapping[j]=r;r+=1
   hidden=hidden[[mapping[i]for i in mask if i in mapping]]
 else:assert hs==0
 return k,values,elapsed,hs,ti,hidden
def run(tag,limit='32'):
 path=Q/'cost'/tag
 seeds=read(Q/'diag/targets/done.json')[:int(limit)]
 polab.prepare(path,'p10',dict(mode='offline',seeds=[v['seed']for v in seeds]))
 with ProcessPoolExecutor(1,initializer=polab.boot,initargs=(path,))as pool:
  pool.submit(trial,tag,seeds).result()
def trial(tag,seeds):
 path=polab.base
 live=polab.live
 for lane in live.nv.LAB.lanes.values():lane.clock=Counter()
 from row_fast import host_cards
 cache=[]
 def view(_,inputs,out):cache.append(inputs[0].detach().numpy())
 handles=[lane.sc.model.head[-1].register_forward_hook(view)for lane in live.nv.LAB.lanes.values()]
 counts=Counter();records=[];prior=set()
 for item in seeds:
  check(0,1000)
  f=read(resolve(item['artifact'],Q/'diag/targets'))
  w=f['a']['world'];eid={v['step']:v for v in w['ov_fights']};p=w['por']
  for u,r,(deck,q),saved in zip(w['search_log'],p['roots'],p['twins'],f['judge'],strict=True):
   info=eid[r[0][1]]
   name=('B40'if info['entry']['act']==1 else live.W)if info['room']in ('Elite','Boss')else 'JB'
   lane=live.nv.LAB.lanes[name]
   for label,n in [('L96',0),('Focus96',2),('Focus192',4),('Focus448',5)]:
    options=q[n-1]['choices']if n else u['options']
    if len(options)<2:continue
    if n:assert q[n-1]['variant']==6 and q[n-1]['cap']==int(label[5:])
    b=wire(options,deck);full=orjson.loads(b);host_cards(full)
    assert full['c_menu']==options and full['deck']==deck
    if name not in prior:
     for j in range(4):grade(b,lane,j%2,cache)
     prior.add(name)
    order=counts[label]%2;counts[label]+=1
    norm={j:grade(b,lane,j,cache)for j in [order,1-order]}
    l,x,lcost,actual,_,h=norm[0];s,v,m,kept,ti,h2=norm[1]
    baseDiff=max(abs(i-j)for i,j in zip(x,saved[n],strict=True))
    assert baseDiff<.0002
    delta=[abs(i-j)for i,j in zip(x,v,strict=True)]
    assert (h is None)==(h2 is None)
    records.append(dict(label=label,seed=w['world'],step=u['step'],room=info['room'],lane=name,order=order,count=len(x),
      rows=actual,unique=kept,baseline=lcost,variant=m,lookup=ti,savedDelta=baseDiff,maxDelta=max(delta),
      changes=sum(d!=0. for d in delta),hiddenChange=int(h is not None and not np.array_equal(h,h2)),hiddenDelta=0 if h is None else float(abs(h-h2).max()),choiceChange=int(l!=s)))
  progress('offline C',count=len(records),seeds=counts,host=health())
 for v in handles:v.remove()
 put(path/'records.gz',records)
 put(path/'done.json',dict(n=len(records),seen=counts,receipt=bind(path/'records.gz',path)))
 out=[]
 for label in sorted(counts):
  g=[u for u in records if u['label']==label]
  out.append(dict(label=label,n=len(g),**{k:sum(v[k]for v in g)for k in ['count','rows','unique','baseline','variant','lookup','changes','choiceChange','hiddenChange']},
     **{k:max(v[k]for v in g)for k in ['maxDelta','savedDelta','hiddenDelta']}))
 table(X/'tables'/('cost-'+tag+'.csv'),out)
 print(now(),out)
