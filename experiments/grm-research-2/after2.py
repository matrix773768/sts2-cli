"""Queue a bounded development control only after the named upstream run has passed."""
from base2 import *
from follow2 import watch
if __name__=='__main__':
 k=sys.argv[1];t=time.monotonic()
 while not any(z['job']==k for z in log('jobs')):
  guard();assert time.monotonic()-t<3600
  time.sleep(15)
 watch(k)
 assert left()>int(sys.argv[2]) and not (X/'confirm.json').exists()
