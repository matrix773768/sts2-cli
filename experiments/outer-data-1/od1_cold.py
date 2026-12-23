"""Sequential, reverse-order samples. Separate supervisor, no writer. Only QA files in scratch."""
from foundation import *
from od1_restore import cold
from reader import Dataset
import control
def audit(names):
 verify_pins()
 for key in names:
  ds=Dataset(key);n=len(ds);indices=sorted({0,n//4,n//2,n*3//4,n-1},reverse=True)
  assert len(indices)==5
  file=X/'live'/(key+'-cold.json')
  if file.exists():
   assert [q['position']for q in read(file)['checks']]==indices
   continue
  z=cold(key,indices)
  verify_pins()
  put(file,dict(at=now(),checks=z,source=fh(HERE/'od1_restore.py'),observer=fh(U/'observer.json')))
  print(key,indices,sum(len(q['rooms'])for q in z),sum(q['steps']for q in z))
def run(*args):
 if args[0]=='child':
  assert args[1]=='review'and sys.stdin.readline().strip()=='begin'
  audit(args[2:])
 else:
  control.__file__=__file__
  return control.supervise(['review',*args])
if __name__=='__main__':sys.exit(run(*sys.argv[1:]))
