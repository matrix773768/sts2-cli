"""Optional Windows recovery from the sealed archive. Read only. No fitting, updates or new tasks."""
from common import *
def check(all_cases=False):
 import offline
 offline.verify()
 if all_cases:offline.assets(D)
 from portable import models
 from solve import solve,equivalent,LIBHASH
 from sidepanels import active,stream
 from verify import independent,check_active
 assert fh(TMP/'engine.dll')==fh(D/'native/engine.dll')==LIBHASH
 trees=models();closed=codecheck('submission');delivery=codecheck('delivered')
 for tag in ('main','active','stream'):
  cases=names(tag)[::-1]if all_cases else names(tag)[:1]
  for c in cases:
   p=path('pred/'+tag,c);a=path('scores/'+tag,c)
   assert closed[tag][c]==fh(p)==block(a)['input']
   assert delivery['bound'][c]==[fh(path('public',c)),fh(path('model',c))]
   assert delivery['private'][c]==fh(path('private',c))
   if tag=='active':assert delivery['pool'][c]==fh(path('oracle',c))
   if tag=='stream':assert delivery['added'][c]==[fh(path('transition/'+str(i),c))for i in range(1,13)]
   if tag=='main':solve(c,trees,128,p,True)
   else:equivalent(load(p),(active if tag=='active'else stream)(c,trees['E0'],True))
   pub=load(path('public',c));priv=load(path('private',c));z=load(p);score=load(a)
   if tag=='active':assert check_active(c,pub,priv,z,score)==768
   else:
    ans,cost=independent(priv,pub,z,tag)
    assert np.array_equal(ans,score['table'])and np.array_equal(cost,load(path('proof/'+tag,c))['count'])
   print(now(),tag,c,'replay PASS',flush=True)
if __name__=='__main__':
 import argparse
 parser=argparse.ArgumentParser()
 parser.add_argument('--all',action='store_true')
 check(parser.parse_args().all)
