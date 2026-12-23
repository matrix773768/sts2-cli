"""Queue handoff on clean process exit only. No restart or implicit retries."""
from base2 import *
def watch(k):
 t=time.monotonic()
 while True:
  guard()
  z=next(r for r in reversed(log('jobs'))if r['job']==k)
  if 'end'in z:
   assert not z['error'],z
   break
  assert time.monotonic()-t<9000
  time.sleep(18)
if __name__=='__main__':watch(sys.argv[1])
