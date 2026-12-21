"""Wait for the declared receipts without inspecting model results. No experiment is launched."""
from core import *
from run import modes
def wait(a,phase):
 paths=[npfile(a,i,k).with_suffix('.check')for i in range(6)for k in modes(i)]
 if phase=='paths':paths+=[D/'paths'/(stem(a,i,'evidence')+'.npz') for i in range(6)]
 last=time.monotonic();size=0
 while True:
  count=sum(f.is_file()for f in paths)
  if count==len(paths):break
  if count>size:last=time.monotonic();size=count
  if time.monotonic()-last>900:raise TimeoutError(f'no progress on {a}')
  time.sleep(12)
 def call(*args):
  print(now(),args,flush=True)
  subprocess.run([sys.executable,'-B','-X','utf8','-u',*args],check=True,creationflags=0x08000000)
 if phase=='cold':call('validate.py','cold',a)
 else:
  call('paths.py',a)
  call('validate.py','record',a)
if __name__=='__main__':
 assert sys.argv[1]in ARMS and sys.argv[2] in ('paths','cold')
 wait(*sys.argv[1:])
