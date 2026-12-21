from pilot5 import check
from train5 import *
from kit.check_pairs import score
def negative():
 assert check()
 results=['paid','reference','empty','ordering','wrong_world','before_mask','overrun','zero_division']
 d=read('kit/fixture.json');r=[orjson.loads(a)for a in Path('kit/fixture.jsonl').read_bytes().splitlines()]
 for k,patch in [('duplicate',r+r[:1]),('omission',r[1:]),('visible',[dict(r[0],visible='OTHER')]+r[1:]),('zero_leak',[dict(z,calls=0)for z in r])]:
  try:score(d,patch);raise AssertionError('accepted '+k)
  except ValueError:results.append(k)
 t=read('split.json')
 for key in ['primary','L6-17']:
  try:course(0,key);raise RuntimeError
  except AssertionError:results.append('isolation_'+key)
 net,opt=initnet('DV',IDS)
 z=checkpoint(net,opt,1,256,{})
 z['counter']=[1,257]
 try:restore(serialize(z));raise RuntimeError
 except AssertionError:results.append('bad_cursor')
 # ordered sequences and empty set have a separate physical certificate
 from independent import solve
 q=[12,1,-1,1,5,2,0,0,0];cards=[[4,3,0,1,1,0,0,0,0],[1,1,0,1,3,1,0,0,0]]
 assert solve(q,cards)==22 and sum(a[0]*a[1]for a in cards)==13
 results.append('order_strict')
 put('negatives.json',results);print(results)
if __name__=='__main__':
 with job('negatives'):negative()
