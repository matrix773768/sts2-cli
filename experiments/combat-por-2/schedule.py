"""Sequential operator. The numbered dose cannot grow with outcomes. Completed stages are immutable."""
from pobase import *
def invoke(*args):
 assert not paused();safe(2e9)
 print(now(),'launch',args,flush=True)
 code=subprocess.call([sys.executable,'-B','-X','utf8','-u',*map(str,args)],cwd=HERE,creationflags=subprocess.CREATE_NO_WINDOW)
 if code:raise RuntimeError((code,args))
def helper(k,*args):invoke('pojob.py',k,*args)
def samples(tag,build,role,start,n,workers,arms,origin='-',*opt):
 if not (Q/'runs'/tag/'done.json').exists():helper('series',tag,build,role,start,n,workers,arms,origin,*opt)
 j=read(Q/'plans'/f'{tag}.json')
 assert [j['build'],j['role'],j['ids'],j['workers']]==[build,role,list(range(start,start+n)),workers]
 m=read(Q/'runs'/tag/'done.json')
 assert m['ok']==m['n']==n
 return m['teach']
def run(stage):
 assert not ARC and fh(X/'dose.json')==fh(Q/'dose.json')
 dose=read(X/'dose.json');assert dose['tier']=='M'
 if stage=='train':
  tags=['T0','T1'];have=dose['roots'];i=96+dose['shards']
  while have<dose['trainRoots']:
   tag='T'+str(len(tags));left=40 if i==287 else 16
   have+=samples(tag,'l2','train',i,left,8,'mix')
   tags.append(tag);i+=left
   print('teacher roots',have,'worlds',i,flush=True)
   assert i<=8192
  if not (Q/'fit/main/price.json').exists():helper('residual','main',dose['trainRoots'],*tags)
 elif stage=='dev':
  n=dose['dev']
  samples('DD','p10','dev',32,n,8,'donor')
  samples('DV','l2','dev',32,n,8,'Safe,I,II,IL,IIL','DD')
  if not (Q/'review/dev/done.json').exists():helper('reader2','dev','DD','DV')
  if not (Q/'repeat/dev/verified.json').exists():helper('repeat','dev',1,2,'DV')
 else:raise ValueError("Use sequential.py for gated confirmation")
if __name__=='__main__':
 for stage in sys.argv[1:]:run(stage)
