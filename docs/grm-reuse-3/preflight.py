from base import *
import secrets,winreg
def init():
 import sklearn, scipy
 health=safety();a=protect()
 assert a['head']==HEAD and git('diff','--cached','--name-only')==''
 assert not any(D.iterdir())
 with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,'HARDWARE\\DESCRIPTION\\System\\CentralProcessor\\0')as reg:cpu=winreg.QueryValueEx(reg,'ProcessorNameString')[0]
 for k,command,cwd in [('check',['kit/check.py'],H),('help',['kit/score.py','--help'],H),('parent',['offline.py'],P),('portable',['portable.py'],P)]:
  z=subprocess.run([sys.executable,'-B','-X','utf8',*command],cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
  put(k+'-out.txt',z.stdout.replace(b'\r',b''))
  assert z.returncode==0 and(k!='check'or b'Ran 12 tests'in z.stdout)
 dep=parent()
 f=js(P/'freeze.json')
 ref={}
 for j in range(3):
  name='E'+str(j);p=OLD/'trees/train'/(name+'.npz')
  assert dep.block(p)['hash']==f['trees'][name]and f['selected']['E']==96
  ref[name]=put(path('native',name),p.read_bytes())
 assert put(D/'native/engine.dll',(OLD/'native/engine.dll').read_bytes())==js(P/'plan.json')['dll']
 comp=E/'grm-reuse-1/run01/native/search.dll';assert fh(comp)==js(R/'docs/grm-reuse-1/plan.json')['library']
 gpu=subprocess.check_output(['nvidia-smi','--query-gpu=name,memory.total,memory.free,driver_version','--format=csv']).decode()
 h={v.relative_to(X).as_posix():fh(v)for v in H.rglob('*')if v.is_file()}
 src=Path.home()/'Downloads/GRM-REUSE-3-handoff.zip'
 z=dict(started=START.isoformat(),at=now(),clock=CLOCK,protection=a,host=platform.platform(),cpu=cpu,logical=os.cpu_count(),threads=1,gpu=gpu,python=sys.version,numpy=np.__version__,scipy=scipy.__version__,sklearn=sklearn.__version__,health=health,package=fh(src),files=h,trees=ref,parent_dll=fh(D/'native/engine.dll'),issues=['Default python 3.10 has a CPU-only torch build. Selected existing rep3e-build venv for CUDA and parent isolated 3.12 for teaching.'])
 put('baseline.json',z)
 assert fh(OLD/'private/seed.gz')==js(P/'roster.json')['private']
 old=unpack(OLD/'private/seed.gz')
 ids={};roots={}
 for group,n in [('pilot',2),('train',16),('dev',4),('main',48)]:
  ids[group]=[]
  for _ in range(n):
   c=secrets.token_hex(10);s=(1<<202)+secrets.randbits(200)
   assert c not in old and c not in roots and s not in old.values()and s not in roots.values()
   ids[group].append(c);roots[c]=s
 general={tag:secrets.randbits(109)for tag in ('pilot','pretrain','monitor','dev','analysis','audit')}
 signed('streams',dict(at=now(),env=ids,seeds=SEEDS,tiers=TIERS,commit={k:sha(raw(v))for k,v in roots.items()},general={k:sha(raw(v))for k,v in general.items()},
   keys=put(D/'private/roots.gz',roots),generic=put(D/'private/functions.gz',general),files=filegroup('clock.json baseline.json base.py preflight.py PROTOCOL.md')|h))
 print(now(),remaining(),a['branch'],z['gpu'],health)
if __name__=='__main__':
 with job('preflight'):init()
