from base4 import *
def counts():
 with np.load(OUT/'train/pool.npz')as pool:seen={tuple(r)for r in pool['train'][:,:14].tolist()}
 labels=loadtab('labels');xs=[];allrows=[]
 lookup=defaultdict(Counter)
 for k in range(104):
  q=OUT/'formal'/f'{k:03d}'
  z=read(q/'pred.gz');ss=read(q/'inputs.gz');yy=read(q/'truth.gz')
  ctr=Counter();fam=['main','parallel','chain','synthetic'][0 if k<32 else 1 if k<36 else 2 if k<40 else 3]
  for obs,pair,tt in zip(z,ss,yy):
   assert obs[0]==[0]*7
   for r,s,t in zip(obs[1][0],pair,tt):
    e,b,h,m,cost,mag,draw,n,hand,actor,vs=s;units={v['slot']:v for v in vs}
    g=units[actor]['grammar'];key=(*g,-1,0,0,1,1,n)
    assert r['act']==(n if g[1]==6 else g[1])*2+g[2]
    lookup[fam,'action'][key]+=1
    ctr['actions']+=1;ctr['unknown_actions']+=int(key not in seen)
    assert t['events'][0][4]==cost
    for a in t['events']:
     if a[0]in (0,1):
      assert mag+(units[a[6]]['level']if a[6]else 0)==a[4]
      ctr['printed']+=1
     if a[1]!=actor:assert units[a[1]]['level']==a[4];ctr['listener_qty']+=1
    for j,tp,ph,slots in r['casts']:
     event_owner=r['events'][j][2]
     for slot,code in slots:
      v=units[slot];kind,prog,ex,w,p,op,opposite,once=v['grammar']
      rel=int(event_owner!=v['owner'])
      key=(*v['grammar'],tp,ph,rel,v['active'],v['charges'],0)
      eligible=tp==w and ph==p and rel==opposite and v['active']and (not once or v['charges'])
      expected=op+4*once if eligible else 0
      ctr['queries']+=1;ctr['yes']+=int(code>0);ctr['extra']+=int(code>0 and not expected)
      ctr['miss']+=int(code==0 and expected>0);ctr['wrong']+=int(code!=expected)
      lookup[fam,'positive' if code else 'none'][key]+=1
      if code>4:v['charges']=0
  xs.append(dict(group=k,panel=fam,**ctr))
 for (fam,topic),keys in sorted(lookup.items()):
  allrows.append(dict(panel=fam,topic=topic,distinct=len(keys),seen=len(keys.keys()&seen),occurrences=sum(keys.values()),unseen=sum(v for k,v in keys.items()if k not in seen)))
 tab('exposure',allrows);tab('broadcast',xs)
 print(allrows[:6]);print({f:sum(v.get(f,0)for v in xs)for f in ['queries','yes','extra','miss','wrong','actions','unknown_actions','printed','listener_qty']})
if __name__=='__main__':
 with job('eligibility-audit'):counts()
