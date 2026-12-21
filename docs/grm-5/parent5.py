"""Isolated reader. No imports of production initializers in GRM-4."""
from base5 import *
def cpp(calls,i):
 f=O4/f'trace{i}.exe';assert fh(f)==read(F/'engines.json')[i]['hash']
 q=subprocess.run([f,'single'],input=b''.join(enc(c)[1:-1].replace(b',',b' ')+b'\n'for c in calls),capture_output=True,check=True,creationflags=0x8000000)
 return [orjson.loads(r)for r in q.stdout.splitlines()]
def query(i=0):
 # real instances, two powered hits plus exhaust responses in their original local states
 out=[];cmd=[]
 for k in [0,1,2,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23]:
  rows=read(O4/f'formal/{k:03d}/raw.gz')[0];xp=read(O4/f'formal/{k:03d}/inputs.gz')
  for j in range(256):cmd.append(rows[2*j+1]);out.append([k,j,xp[j][1]])
 return out,cmd
def adapt():
 # Run the literal parent tensor functions in an isolated namespace. Source SHA checked before use.
 p=audit();assert p==read('parent.json')
 import torch
 from torch import nn
 torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
 file=(F/'learn.py').read_text('utf8')
 env=dict(torch=torch,nn=nn,np=np,math=math)
 for a,b in [('def features','def targets'),('def masked','def snapshot')]:
  exec(file[file.index(a):file.index(b)],env)
 z=torch.load(O4/'train/ckpt12288.pt',map_location='cpu',weights_only=True)
 m=env['Net'](SEEDS);m.load_state_dict(z['net']);m.eval().requires_grad_(False)
 assert sum(t.numel()for t in m.parameters())==7*19389
 cache=np.load(O4/'train/cache.npz');keys=cache['keys'];best=cache['best'];vec=cache['enc'];gs=cache['grammar']
 def evaluate(keys):
  x=torch.from_numpy(env['features'](keys))[None].expand(7,-1,-1)
  raw=env['masked'](m(x),x)
  return m.encode(x).numpy().transpose(1,0,2),raw.argmax(-1).numpy().T-20*(keys[:,8:9]>=0),raw.double().softmax(-1).numpy().transpose(1,0,2)
 with torch.no_grad():
  v,b,probs=evaluate(keys)
  use=np.where(keys[:,8:9,None]<0,probs[:,:,:20],np.pad(probs[:,:,20:],((0,0),(0,0),(0,11))))
  assert np.array_equal(best,b)and np.array_equal(gs,keys[::164,:8])
  assert np.max(abs(use-cache['probs']))<1e-10 and np.max(abs(vec-v[::164]))<1e-6
  # Printed attacks, fixed guard and "per skill". Trigger on exhaust, same or opposite owner.
  cg=[(1,u,e,-1,0,0,0,0)for u in (0,1,2,3,4,5,6,7)for e in range(2)]
  rg=[(2,0,0,w,ph,o,rel,0)for w,ph,o in [(2,1,2),(2,1,3),(3,1,3),(0,0,1),(4,1,1)]for rel in (0,1)]
  key=[(*g,-1,0,0,1,1,n)for g in cg for n in range(4)]+[(*g,t,ph,fo,live,1,0)for g in rg for t,ph in [(2,1),(3,1),(0,0),(4,1)]for fo in range(2)for live in range(2)]
  e,b,_=evaluate(np.array(key))
 expected=np.array([2*(r[-1]if r[1]==6 else r[1])+r[2] if r[8]<0 else r[5]*int(r[3]==r[8]and r[4]==r[9]and r[6]==r[10]and r[11])for r in key])
 # save raw categorical responses including unsupported in-domain mistakes
 outkey=savearr(OUT/'parent.npz',keys=np.array(key),vec=e,best=b,truth=expected,seeds=np.array(SEEDS))
 m4=np.load(O4/'metrics.npz')
 assert np.all(m4['pred']==m4['truth'][:,:,None])
 for gate in [4,6,7,8,9,10,12]:assert np.all((m4['pred'][...,1]>=gate)==(m4['truth'][:,:,None,:,1]>=gate))
 info=dict(weights=FROZEN,table=outkey,seeds=SEEDS,original=len(keys),vec_error=float(abs(vec-v[::164]).max()),maxprob=float(abs(use-cache['probs']).max()),keys=len(key),all_errors=(expected[:,None]!=b).sum(0),torch=torch.__version__,cuda=torch.version.cuda,device=torch.cuda.get_device_name(0))
 print(info)
 put('frozen.json',info)
if __name__=='__main__':
 with job('adapter'):adapt()
