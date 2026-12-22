"""Portable numeric reproduction of the examples in CASES.md. Only NumPy."""
from pathlib import Path
import json
import numpy as np
from itertools import combinations
def check():
 d=json.loads((Path(__file__).parent/'examples.json').read_bytes())
 # The operator index is the fast-moving coordinate.
 atom=list(combinations(range(8),2))
 trip=[(a,i)for a in range(140)for i in range(8)if i not in atom[a//5]]
 quad=[(a,b)for a,b in combinations(range(140),2)if set(atom[a//5]).isdisjoint(atom[b//5])]
 nested=[];join=[]
 for h in range(4200):
  a,i=trip[h//5]
  rest=sorted(set(range(8))-set(atom[a//5])-{i})
  nested.extend((h,j)for j in rest)
  join.extend((h,5*atom.index((u,v))+s)for u,v in combinations(rest,2)for s in range(5))
 grid={'A':atom,'T':trip,'C':nested,'Q':quad,'L':join}
 def ev(x,k,ix):
  ix=np.asarray(ix,dtype=int)
  i,j=np.asarray(grid[k])[ix//5].T
  left=x[i]if k=='A'else ev(x,'T'if k in ('C','L')else 'A',i)
  right=ev(x,'A',j)if k in ('Q','L')else x[j]
  return np.choose((ix%5)[...,None],[left+right,left*right,np.minimum(left,right),np.maximum(0,left-right),np.maximum(0,right-left)])
 checks=0;lessons=0
 for tag,z in d.items():
  shown=np.array(z['given']).T
  vx=np.array(z['held']).T
  assert np.array_equal(ev(vx[:8],'L',z['gold']),vx[8])
  assert np.array_equal(ev(shown[:8],'L',z['gold']),shown[8])
  if tag=='observe':
   pool=np.array(z['pool']).T
   mat=ev(np.concatenate([shown[:8],pool],axis=1),'L',z['ids'])
   assert np.array_equal(mat,z['matrix'])
   assert np.array_equal((ev(vx[:8],'L',z['ids'])==vx[8]).sum(1),z['held_count'])
   for h in range(2):
    active=(mat[:,:4]==shown[8]).all(1)
    order=z['tie'].copy()
    for k in range(13):
     idx=np.flatnonzero(active)
     assert [idx[0]if len(idx)else -1,len(idx)]==z['travel'][h][k]
     if k==12:break
     j=min(order,key=lambda i:(np.unique(mat[idx,4+i],return_counts=True)[1]**2).sum())if h else order[0]
     val=z['observed'][h][k]
     assert j==z['order'][h][k]and val==ev(pool,'L',z['gold'])[j]
     active&=mat[:,4+j]==val;order.remove(j)
   continue
  for q in z['answers'].values():
   ids=q['path'];r=q['rank'];assert len(set(ids))==len(ids)==(r or 128)
   out=ev(shown[:8],'L',ids);ok=(out==shown[8]).all(1)
   assert np.flatnonzero(ok).tolist()==([r-1]if r else [])
   if r:
    assert ids[-1]==q['selected']and (ev(vx[:8],'L',ids[-1])==vx[8]).sum()==q['held']
   checks+=len(ids)
  if 'evidence'in z:
   a=z['evidence'];record=set()
   for t in a['examples']:
    rows=np.array(t['rows']).T
    idx=np.arange(105000)
    hit=idx[(ev(rows[:8,:24],'C',idx)==rows[8,:24]).all(1)]
    assert len(hit)==t['fit']
    win=hit[(ev(rows[:8,24:],'C',hit)==rows[8,24:]).all(1)]
    assert win.tolist()==t['ids']
    assert t['vote']==(win[0]//25 if len(set(win//25))==1 else -1)
    if len(win)==1:record.add(win[0]%25)
    lessons+=1
   assert len(record)==a['contexts']and (len(record)>=2)==a['accepted']
 return dict(cases=len(d),teaching=lessons,paid=checks,observations=24)
if __name__=='__main__':print('PASS',check())
