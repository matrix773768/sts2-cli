"""Public candidate identity, exact purchase masks and the last-mile H/F protocol."""
from pobase import *
from statistics import fmean
def hf_features(options,deck,original):
 import polab,live_co,order_co,numpy as np
 lab=polab.live.nv.LAB
 lane=lab.lanes[polab.live.W];capture=[]
 hook=lane.sc.model.head[-1].register_forward_hook(lambda _,x,y:capture.append(x[0].detach().numpy()))
 try:idx,vals=lane.score(dict(c_menu=options,deck=deck))
 finally:hook.remove()
 assert len(vals)==len(original) and max(map(abs,[x-y for x,y in zip(vals,original)]))<.0001
 active=[j for j,o in enumerate(options)if not o['end'].get('terminal')]
 if not active:return {}
 hidden=np.concatenate(capture,axis=0)
 ends=[options[j]['end']for j in active]
 head=lab.co_model[polab.live.TAG][1]
 return dict(zip(active,live_co.local_eval(order_co.local_features(ends,hidden),head).tolist(),strict=True))
def build(t,commit,obs,room,act,bc=None,cq=None,d=None):
 opts=t['options'];m=len(opts);ref=t['has_reference'];wins=[];items=[];aliases=[];index={}
 def add(a,prior,source,ix=None,proof=None):
  key=tuple(a)
  if key in index:
   z=index[key];aliases.append([z,source,ix]);return z
  z=len(items);index[key]=z
  items.append(dict(id=z,path=a,prior=prior,kind=source,ix=ix,win=proof))
  if proof is not None:wins.append(z)
  return z
 mode='ref' if ref and m>=2 else 'single'
 if bc is not None and bc['quote']is not None:mode='B'
 if mode in ('ref','B'):
  for i,o in enumerate(opts):
   end=o['end'];proved=end['hp']if end.get('terminal') and end['hp']>0 else None
   add(o['actions'],t['scores'][i],'menu',i,proved)
 reveal=[];base=None;disabled=[]
 if mode=='B':base=add([bc['actor']],bc['quote'],'B');reveal.append(base)
 if cq is not None:
  mode='C'
  for c in cq['candidates']:
   if c['id'] in cq['estimates']:
    j=add(c['path'][:1],cq['estimates'][c['id']],'C');reveal.append(j)
    if c['id']=='F':base=j
   else:disabled.append(c['path'][:1])
 if d is not None:
  duel='option'in d
  if duel:assert mode=='ref' and not wins
  elif mode!='B':mode='D'
  for i,(a,v) in enumerate(zip(d['actions'],d['values'])):
   if i==0 and duel:continue
   if v is None:disabled.append([a]);continue
   j=add([a],v,'contest'if duel else 'free');reveal.append(j)
   if not i and base is None:base=j
 if mode in ('C','D')and base is None or mode=='single' or tuple(commit)not in index:
  disabled.extend(q['path']for q in items);mode='single';base=None;items=[];index={};reveal=[];wins=[];aliases=[]
  add(commit,0.,'forced')
 parent=index[tuple(commit)];must=list(dict.fromkeys([parent]+wins+([base]if base!=None else [])))
 order=sorted(range(len(items)),key=lambda j:(-items[j]['prior'],j!=parent,j))
 book=dict(parent=parent,order=order,must=must,wins=wins,base=base,mode=mode,pool=items,dups=aliases,unpriced=disabled,
   original=m,deep=sum(bool(t.get('event')and t['prefix'])for t in t.get('prefixes',[])),legal=t['legal'],
   pending=t.get('pending_root',False),hard=act==2 and room in ('Boss','Elite'),turn=t['turn'])
 if book['hard'] and mode in ('ref','B') and not book['pending']:book['feature']=[[i,x]for i,x in hf_features(opts,obs[3],t['scores']).items()]
 return book
def decide(book,values,opts):
 pool=book['pool'];p=book['parent'];base=book['base'];wins=book['wins']
 assert p in values and all(math.isfinite(v)for v in values.values())
 if len(values)==1:return p,None
 def best(ids):return max(ids,key=lambda j:(values[j],j==p,-book['order'].index(j)))
 def by(tags):return [j for j in values if pool[j]['kind']in tags]
 g=by(('menu',));detail=None
 if g:
  j=best(g)
  if book['mode']=='B' and values[j]<=values[base]+1:j=base
  elif book['hard']and not book['pending']:
   from order_co import select
   choice=pool[j]['ix']
   f=dict(book['feature']);ids={pool[a]['ix']:a for a in g}
   v=[values[ids[i]] if i in ids else -1.e15 for i in range(len(opts))]
   w,detail=select('RL',opts,v,choice,False,lambda ii,_:[f[i]for i in ii]);j=ids[w]
 else:j=base
 reveal=by(('contest',))if book['mode']=='ref'else by(('free','B','C'))
 if reveal and (not g or j==base or book['mode']=='ref'):
  y=best(reveal)
  if values[y]>values[j]+1:j=y
 if wins:
  cert=best(wins)
  if values[j]<=values[cert]:j=cert
 return j,detail
def shortlist(book,limit,identity,carry=None):
 order=book['order'];pool=book['pool'];protect=list(book['must'])
 if carry is not None and carry not in protect:protect.append(carry)
 def fill(must):
  if len(order)<=limit:return order
  take=list(must)
  if len(take)<limit:take+=([x for x in order if x not in take][:1] if limit-len(take)>1 else [])
  used={pool[x]['path'][0]for x in take}
  if len(take)+1<limit:
   v=next((j for j in order if pool[j]['path'][0]not in used),None)
   if v!=None:take.append(v)
  if len(take)<limit:
   take.append(min((j for j in order if j not in take),key=lambda j:sig(['public check',identity,pool[j]['path']])))
  take.extend([j for j in order if j not in take][:max(0,limit-len(take))])
  return [j for j in order if j in take]
 a=fill(book['must']);b=fill(protect)
 return b,protect,[j for j in a if j not in b]
def run(book,opts,order,must,read,mode,k0,k,depth=2):
 n=len(order);r=min(n,max(len(must),2,(n+4)//5));q=n*k0+r*(k-k0)
 p=book['parent'];assert p==must[0] and set(must)<=set(order)
 assert 1<=k0<=k
 means={};seen=[];first={};seq=[]
 def pay(ids,a,b):
  for h in range(a,b):
   for j in ids:
    v=read(j,h,depth)
    assert math.isfinite(v);seen.append([j,h]);means.setdefault(j,[]).append(v)
 def leading(prior,n):
  keep=set(must+[i for i in prior if i not in must][:n-len(must)])
  return [i for i in order if i in keep]
 if mode=='Race':
  pay(order,0,k0);first={j:fmean(row)for j,row in means.items()}
  ranks=sorted(order,key=lambda i:(first[p]-first[i],i!=p,order.index(i)))
  final=leading(ranks,r);pay(final,k0,k)
 elif mode=='Top':
  final=leading(order,q//k);pay(final,0,k)
 else:
  assert mode=='Sync';final=order;pay(final,0,k)
 values={j:fmean(means[j])for j in final}
 j,hf=decide(book,values,opts)
 return dict(j=j,kept=final,order=order,must=must,mode=mode,k=k,k0=k0,depth=depth,q=q,
    first=[[j,v]for j,v in first.items()],values=list(map(list,values.items())),hf=hf,paid=seen)
