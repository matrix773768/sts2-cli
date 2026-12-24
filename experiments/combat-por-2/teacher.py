"""Within-root differences. Labels exist only for actual scored, non-terminal native C endpoints."""
from pobase import *
def extract(a):
 w=a['world']
 h=w['por']['light']
 if not h['labels']:return []
 out=[]
 for t,ls in zip(w['search_log'],h['labels'],strict=True):
  if len(ls)<2 or 'scores'not in t:continue
  candidates=[]
  assert len(t['scores'])==len(t['options'])
  for j,price,features in ls:
   u=t['options'][j]
   assert not u['end'].get('terminal') and len(features)==24 
   if price>=5000:continue
   y=t['scores'][j]
   if y is None:continue
   assert math.isfinite(y)
   # Links to the untouched menu by index. No result, C board, UID or event features.
   candidates.append([j,price,features,y])
  if len({tuple(x[2])for x in candidates})<2:continue
  out.append([t['step'],candidates])
 return out
def bake(path,tags,limit):
 import series
 roots=[];anc=[];hist=Counter();index=[]
 for tag in tags:
  spec=read(Q/'plans'/f'{tag}.json');base=Q/'runs'/tag
  assert spec['role']in ('train','dev')
  for i in spec['ids']:
   for m in series.get(tag,i):
    if not m['ok']:continue
    a=read(resolve(m['artifact'],base))
    for idx,w in enumerate(a['entries']):
     z=extract(w)
     assert len(z)==m['items'][idx]['teach']
     for step,c in z:
      if len(roots)>=limit:break
      roots.append(c);index.append([tag,i,m['arm'],idx,step])
      anc.append(m['seed']);hist[m['arm']]+=1
   if len(roots)>=limit:break
  if len(roots)>=limit:break
 data=dict(anc=anc,roots=roots,index=index)
 put(path,data)
 return dict(path=bind(path,Q),n=len(roots),ancestors=len(set(anc)),per=Counter(map(str,anc)),origins=hist,examples=sum(map(len,roots)))
