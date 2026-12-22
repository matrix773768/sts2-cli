"""Public-only forward pass. One question, same endpoint backend, finite memory."""
from routing import *
def label(q,j,m,g):
 return f'E{j}'if m=='E'else f'{m}{j}-{q}-{g:.2f}'
def entries(tag,c,delta=None):
 p=path('roles/'+tag,c);v=load(p)
 if tag=='main':
  f=codecheck('freeze')
  assert fh(p)==js(X/'roles-main.json')['files'][c]
  levels=[f['scale']];doses=[1024];ns=f['ns']
 elif tag=='pilot':doses=[16];levels=[1.45];ns=1
 else:
  cfg=codecheck('plan');ns=cfg['ns'];levels=cfg['levels'];doses=cfg['doses']
 assert np.array_equal(load(path('public',c))['id'],v['id'])
 t=v['labels'].tolist();all_rows=[]
 for j in range(ns):
  all_rows.append((label(0,j,'E',0),j,None,None,0.))
  for q in doses:
   for scale in levels:
    for m in 'DFG':
     k=t.index(f'{q}/{j}/{m}')
     all_rows.append((label(q,j,m,scale),j,v['active'][k].astype('f8'),v['pair'][k].astype('f8'),scale))
 return all_rows
def solve(tag,c,cold=False):
 f=path('pred/'+tag,c)
 if not cold and block(f):return fh(f)
 if tag=='main':
  assert not (X/'unblind.json').exists()or cold
  codecheck('freeze')
  if cold:assert codecheck('submission')['main'][c]==fh(f)
 data=entries(tag,c)
 z=evaluate(tag,c,data,128,cold)
 if cold:same(load(f),z)
 else:save(f,z,public=fh(path('public',c)),roles=fh(path('roles/'+tag,c)),seconds=z['wall'].item())
 return fh(f)
def process(tag,start,step,mode):
 cases=names(tag)
 if tag=='pilot':cases=cases[1:]
 cold=mode=='cold'
 cases=cases[int(start)::int(step)]
 tick=time.monotonic();record={}
 for i,c in enumerate(reversed(cases)if cold else cases):
  record[c]=solve(tag,c,cold)
  progress('CPU-'+tag+'-'+mode+'-'+start,i+1,len(cases),tick,'answer.py '+' '.join(sys.argv[1:]))
 put(f'cpu-{tag}-{mode}-{start}.json',dict(at=now(),items=record,time=time.monotonic()-tick))
if __name__=='__main__':
 with job('cpu-'+'-'.join(sys.argv[1:])):process(*sys.argv[1:])
