"""Frozen comparison roster, using distinct exposure units for neural and symbolic arms."""
from local import *
def grids():
 d=defaultdict(set)
 for r in readtab('first'):d[int(r['level'])].add(int(r['n']))
 return d
def workloads(symbol):
 def req(panel,l,u,k=64,effect='clean'):
  return (panel,l,u,k,effect)
 for l in range(6):
  if symbol:
   points=sorted(set(DOSES+(TRAIN[l],))|grids()[l])
  else:points=sorted({0,256,512,1024,STEPS[l]})
  for u in points:
   yield req('dev'+str(l),l,u)
   if not symbol or u in DOSES or u==TRAIN[l]:
    yield req('retro'+str(l),l,u)
 end=lambda l:TRAIN[l]if symbol else STEPS[l]
 for l in range(5):
  yield req('retro'+str(l),5,end(5))
 for panel in TRANSFER:yield req(panel,5,end(5))
 for l,u in STAGES:
  d=256 if l==3 and u==256 else end(l)
  yield req('prior32',l,d)
  yield req('primary',l,d)
 yield req('prior',5,end(5))
 for k in BUDGET[:-1]:yield req('primary',5,end(5),k)
 yield req('primary',5,end(5),64,'twin')
 for g in (15,16,17):
  yield req(f'high{g}',5,end(5))
  if symbol:
   for u in (1,4):yield req(f'high{g}',g,u)
def jobkey(spec):return '_'.join(map(str,spec))
def calls(panel,effect='clean',prompts=False):
 block=panel if panel!='prior32'else 'prior'
 f=D/('prompts' if prompts else 'call')/(block+'.gz')
 assert fh(f)==js(X/'issued.json')['panels'][block]['queries' if prompts else 'public']
 r=unpack(f)
 if panel=='prior32':r=r[:128]
 if effect=='twin':
  assert panel=='primary' and all((r[i] if prompts else r[i][0])==(r[i^1] if prompts else r[i^1][0])for i in range(len(r)))
  if not prompts:r=[[q,r[i^1][1]]for i,(q,w)in enumerate(r)]
 return r
def earned(panel):
 block='prior'if panel=='prior32'else panel
 f=D/'vault'/(block+'.gz')
 assert fh(f)==js(X/'issued.json')['panels'][block]['truth']
 z=unpack(f)
 if panel=='prior32':return z[:128]
 return z
def stagekeys(symbol):return ['%d-%d'%(l,256 if l==3 and u==256 else TRAIN[l] if symbol else u)for l,u in STAGES]
def setname(name):return 'symbol' if name in SYM else name
def sigs(qs):return sorted(set(map(B.signature,qs)))
def where(kind,spec):return D/'pred'/kind/(jobkey(spec)+'.npz')
def freeze_id():
 q=codecheck('freeze')
 assert q['plan']==fh(X/'plan.json')
 return fh(X/'freeze.json')
