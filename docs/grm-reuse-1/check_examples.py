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
 contexts=set();votes=0
 for z in d['lessons']:
  k=z['tree'];raw=np.array(z['rows']).T;assert raw.shape==(9,56)
  indices=np.arange(5*len(grid[k]))
  diff=ev(raw[:8,:24],k,indices)-raw[8,:24]
  ok=indices[(diff==0).all(1)];assert len(ok)==z['before']
  test=ev(raw[:8,24:],k,ok)==raw[8,24:]
  after=ok[test.all(1)].tolist()
  assert after==z['survived']and z['gold']in after
  chosen={grid[k][i//5][0]for i in after}
  assert z['vote']==(next(iter(chosen))if len(chosen)==1 else -1)
  if k=='T':votes+=z['vote']==d['atom']
  elif len(after)==1 and z['vote']==d['source']:contexts.add((nested[after[0]//5][1],after[0]%5))
 assert votes==d['votes']and len(contexts)==d['contexts']>=2 and d['source']in d['library']
 for tag,z in d['cases'].items():
  xy=np.array(z['rows']+z['held']).T;x=xy[:8];y=xy[8]
  k=z['tree'];assert xy.shape==(9,152)and (ev(x,k,z['gold'])==y).all()
  for a in z['methods'].values():
   ids=a['checked'];q=a['rank'];assert len(set(ids))==len(ids)==min(32,q or 32)
   out=ev(x[:,:24],k,ids);t=y[:24]
   stat=np.vstack([(out==t).mean(1),(abs(out-t)/(out+t+1)).mean(1),(out>t).mean(1)]).T
   assert np.allclose(stat,a['residual'],rtol=0,atol=1.e-7)
   assert np.flatnonzero((out==t).all(1)).tolist()==([q-1]if 0<q<=32 else [])
   if q:
    b=ev(x,k,a['choice']);assert (b[:24]==t).all()and (b[24:]==y[24:]).sum()==a['n_pass']
    if q<=32:assert ids[-1]==a['choice']
   if k=='L':assert sum(join[h//5][0]in d['library']for h in ids)==a['promoted']
 return [len(d['lessons']),votes,len(contexts),len(d['cases'])]
if __name__=='__main__':print('checked',check())
