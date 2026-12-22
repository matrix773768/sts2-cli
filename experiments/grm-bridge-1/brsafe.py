"""Drain a dead stream. Only a documented native panic can create a supplemental flag."""
from brbase import *
import brstrict
def recover():
 roster={*ids('natural')};changed=[]
 for p in (U/'incidents').glob('*.json'):
  v=read(p);j=v.get('args');e=v.get('trace','')
  if not j or j[0]!='natural'or 'collect.rs:'not in e or 'panicked'not in e:continue
  assert j[1]in roster and j[2]in ARMS
  path=U/f'secondary/{j[1]}-{j[2]}.json'
  if not path.exists():
   put(path,dict(job=j,reason='original native planning failure; no primary outcome',role='sensitivity only'))
   changed.append(j)
 print(now(),'registered actual native failures only:',changed,flush=True)
 return len(changed)
if __name__=='__main__':
 with job():
  recover()
  for restart in range(10):
   try:
    brstrict.run(int(sys.argv[1]))
    break
   except (OSError,RuntimeError)as e:
    put(U/f'incidents/stream-{time.time_ns()}.json',dict(trace=traceback.format_exc()))
    if not recover()and (not isinstance(e,OSError)or restart>5):raise
    guard()
  else:raise RuntimeError('streams')
