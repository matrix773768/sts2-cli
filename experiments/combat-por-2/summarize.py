"""Pair first, then weight ORIGINAL ancestors equally. No post-hoc menu pooling."""
from pobase import *
import numpy as np
from reader2 import fetch
from statistics import fmean
from itertools import chain
def batches(tags):
 for t in tags:
  for j in fetch(t,t):yield j
def strata(base,donor,i):
 yield 'all'
 yield 'donor/'+donor
 yield 'act/'+str(base['act'])
 yield 'room/'+base['room']
 yield 'boss/'+str(base['act'])if base['room']=='Boss' else 'ordinary+elite'
 yield 'targets/'+('multi' if base['targets']>1 else 'single')
 yield 'barrier/'+('yes'if base['dial']['roomsWithEvents']else 'no')
 yield 'act-room/'+str(base['act'])+'/'+base['room']
 if i<64:yield 'cost-check'
def fight_load(tag,bridge=None,idx=None):
 by={};b={i:s for i,seed,s in fetch(bridge,bridge)}if bridge else None
 for i,seed,en in fetch(tag,tag):
  if b is not None and i not in b:continue
  if idx is not None and i>=idx:continue
  mix=en if b is None else en+b[i];k=mix[0]['donor']
  assert all(t['donor']==k for t in mix)
  by[i]=[seed,k,{t['arm']:t['items']for t in mix}]
 return by
def find_pairs(arr,who,ref,allgroups=True):
 pool=defaultdict(list);nMissing=0;empty=0
 for i,(seed,donor,d)in arr.items():
  a=d[who];b=d[ref];base=d['Safe'];assert len(a)==len(b)==len(base)
  if not base:empty+=1
  for r,l,q in zip(a,b,base):
   if not (r['ok']and l['ok']):nMissing+=1;continue
   assert (r['entry'],r['name'],r['targets'],r['id'])==(l['entry'],l['name'],l['targets'],l['id'])
   cats=list(strata(q,donor,i))if q['ok']and allgroups else ['all']
   for k in cats:pool[k].append([i,r,l])
 return pool,nMissing,empty
def interval(arr,label,two=False):
 n=len(arr);assert n;values=np.array(arr,float)
 code=int(sig(['P2-paired',label,20261224])[:12],16)
 draw=np.random.default_rng(code)
 blocks=[]
 for j in range(0,10000,500):
  ids=draw.integers(0,n,(500,n),dtype=np.int32)
  blocks.append(values[ids].mean(axis=1))
 m=np.concatenate(blocks)
 q=np.quantile(m,[.025,.975,1/120,1-1/120],axis=0)
 return values.mean(axis=0),q
def winloss(list0):return sum(r['win']>l['win']for _,r,l in list0),sum(r['win']<l['win']for _,r,l in list0)
def fight_summary(data,title,contrasts):
 sums=[];pairs=[]
 for k in data[next(iter(data))][2]:
  groups=[d[k]for _,_,d in data.values()];allcases=sum(groups,[])
  valid=[v for v in allcases if v['ok']]
  a=[[v for v in row if v['ok']]for row in groups];a=[row for row in a if row]
  def avg(field):return fmean(fmean(v[field]for v in row)for row in a)
  sums.append(dict(panel=title,arm=k,ancestors=len(data),withFacts=len(a),total=len(allcases),failed=len(allcases)-len(valid),
    won=sum(v['win']for v in valid),victory=avg('win'),hp=avg('hp'),drinks=avg('drinks'),potionTotal=sum(v['drinks']for v in valid),
    turns=avg('turns'),length=avg('actions'),limits=sum(v['status']=='ActionLimit'for v in allcases if not v['ok']),
    stalled=sum(v['turns']>12 for v in valid),hpGross=fmean(v['hp']for v in valid),
    cpuGross=fmean(v['cpu']for v in valid),cpu=avg('cpu')))
 for k,ref in contrasts:
  group,missing,empty=find_pairs(data,k,ref,title=='AF')
  for kind,arr in sorted(group.items()):
   uid=defaultdict(list)
   for i,r,l in arr:uid[i].append((r,l))
   fields=['hp','win','drinks','turns','actions','cpu']
   per=[[fmean(r[f]-l[f]for r,l in pack)for f in fields]for pack in uid.values()]
   point,qs=interval(per,[title,kind,k,ref])
   gain,loss=winloss(arr);item=dict(panel=title,subset=kind,arm=k,ref=ref,ancestors=len(uid),battles=len(arr),
       absent=missing if kind=='all'else None,empty=empty if kind=='all'else None,recovered=gain,lost=loss,
       wins=sum(z[1]['win']for z in arr),refWins=sum(z[2]['win']for z in arr),late=sum(v[1]['turns']>v[2]['turns']for v in arr),
       early=sum(v[1]['turns']<v[2]['turns']for v in arr),cpuRatio=sum(v[1]['cpu']for v in arr)/max(1e-12,sum(v[2]['cpu']for v in arr)))
   for j,key in enumerate(fields):
    item.update({key:point[j],key+'95L':qs[0,j],key+'95H':qs[1,j]})
   pairs.append(item)
 return sums,pairs
def world_load(tags,bridge=None):
 ref={i:s for i,seed,s in fetch(bridge,bridge)} if bridge else None
 m={}
 for i,seed,row in batches(tags):
  if ref is not None and i not in ref:continue
  assert i not in m
  m[i]={r['arm']:r['items'][0] for r in (row if ref is None else row+ref[i])}
 return m
def world_summary(m,title,contrasts):
 sums=[];pairs=[];n=len(m)
 for k in next(iter(m.values())):
  rows=[t[k]for t in m.values()];g=[v for v in rows if v['ok']]
  w=sum(v['win']for v in g);reach=sum(v['boss2']for v in g);unknown=n-len(g)
  row=dict(panel=title,arm=k,n=n,valid=len(g),unknown=unknown,limits=sum(v.get('status')=='ActionLimit' or v.get('reason')=='ActionLimit' for v in rows),
    wins=w,low=w/n,high=(w+unknown)/n,pairedRate=w/len(g),act1=sum(v['act1']for v in g),boss=reach,
    conversion=w/reach if reach else None,potions=sum(v['drinks']for v in g),battles=sum(v['fights']for v in g),
    cpu=fmean(v['cpu']for v in g),actions=fmean(v['actions']for v in g))
  sums.append(row)
 for k,ref in contrasts:
  arr=[(i,d[k],d[ref])for i,d in m.items()if d[k]['ok']and d[ref]['ok']]
  gain,loss=winloss(arr)
  worst=sum(d[k].get('win',0)-d[ref].get('win',1)for d in m.values())/n
  best=sum(d[k].get('win',1)-d[ref].get('win',0)for d in m.values())/n
  fields=['win','act1','boss2','drinks','actions','cpu']
  point,q=interval([[r[f]-l[f]for f in fields]for i,r,l in arr],[title,k,ref])
  r=dict(panel=title,arm=k,ref=ref,n=n,paired=len(arr),wins=sum(x['win']for _,x,_ in arr),refWins=sum(y['win']for _,_,y in arr),
   recover=gain,drop=loss,bothBoss=sum(x['boss2']and y['boss2']for _,x,y in arr),bothWins=sum(x['win']and y['win']for _,x,y in arr),
   missingLow=worst,missingHigh=best,lookLow=q[2,0],lookHigh=q[3,0])
  for j,f in enumerate(fields):r.update({f:point[j],f+'95L':q[0,j],f+'95H':q[1,j]})
  pairs.append(r)
 return sums,pairs
def compute():
 stages=read(Q/'looks/panels.json');protocol=read(X/'protocol.json');nom=protocol['decision']['nominated']
 vals=dict(fight=[],fpair=[],world=[],wpair=[])
 for t,arr,tests in [('AF',fight_load('AF'),[('II','I'),('I','Safe'),('II','Safe'),('IL','I'),('IIL','II')]),
                   ('AB',fight_load('AF','AB'),[('Safe','W')])]:
  left,right=fight_summary(arr,t,tests);vals['fight']+=left;vals['fpair']+=right
 for j in range(len(stages)):
  left,right=world_summary(world_load(stages[:j+1]),stages[j],[('II','Safe'),('II','I'),(nom,nom[:-1]),('I','Safe')])
  vals['world']+=left;vals['wpair']+=right
 left,right=world_summary(world_load(stages,'AW'),'AW',[('Safe','W')])
 vals['world']+=left;vals['wpair']+=right
 for k,r in vals.items():table(X/f'{k}.csv',r)
 put(X/'results.json',vals)
 print('AF',[(r['arm'],r['won'],round(r['hp'],4))for r in vals['fight']if r['panel']=='AF'])
 print('AN',[(r['arm'],r['wins'],r['unknown'])for r in vals['world']if r['panel']==stages[-1]])
 print('pairs',[(r['panel'],r['arm'],r['ref'],round(r['win'],5))for r in vals['wpair']])
if __name__=='__main__':compute()
