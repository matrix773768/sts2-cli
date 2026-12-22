"""Training-only GPU utilization probe. Native worker ledgers meter their own CPU ticks."""
from brbase import *
def run(args):
 assert not (U/'models/fit/index.json').exists()and args==['fit','20','5','64']
 with subprocess.Popen([sys.executable,'-B','-X','utf8','-u',str(HERE/'brtrain.py'),*args])as p:
  while p.poll()is None:
   try:
    x=subprocess.check_output(['nvidia-smi','--query-gpu=utilization.gpu,memory.used,power.draw','--format=csv,noheader,nounits'],timeout=8,creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()
    values=list(map(float,x.split(',')))
   except Exception as e:values=[repr(e)[:200]]
   emit('gpu',dict(at=now(),status=health(),util_memory_power=values))
   try:p.wait(timeout=.75)
   except subprocess.TimeoutExpired:pass
 assert p.returncode==0
if __name__=='__main__':
 with job():run(sys.argv[1:])
