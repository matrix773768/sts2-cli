"""Incremental scheduling only. The locked trace implementation also runs standalone in paths.py."""
from paths import *
def generate():
 check();m=machine(source,P);rows=frozen('new');data=m.Batch(rows);refs=truth(rows)
 order=[(a,i)for i in range(6)for a in ARMS]
 last=time.monotonic()
 while order:
  for a,i in order[:]:
   if not npfile(a,i,'new').with_suffix('.check').exists():continue
   dest=D/'paths'/(stem(a,i,'evidence')+'.npz')
   if not dest.exists():
    safety()
    r=trace(m,data,refs,arr(a,i,'new'),arr(a,0,'new'))
    b=io.BytesIO();np.savez_compressed(b,**r);put(dest,b.getvalue())
   print(now(),a,i,'saved',flush=True)
   order.remove((a,i));last=time.monotonic()
  if order:
   if time.monotonic()-last>900:raise TimeoutError('no new arm receipts, stop helper')
   time.sleep(15)
if __name__=='__main__':
 with job('trace-queue'):generate()
