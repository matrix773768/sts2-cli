"""Frozen transfer and independent analysis. No generator or scoring import."""
from transfer import *
MODES=('R','I','M','I0','M0')
def exam_inputs(pub,m,mode):
 from settings import reorder,pairs
 r=mode[0];n=len(pub['bg'])
 hidden=np.full(n,len(mode)==2 or r=='R')
 view=[pub[r+k][:,:m]for k in ('x','y','parent','col')]
 v=reorder(*view,rng('independent-row',m,r),hidden)
 v['links']=pairs(v['x'],rng('independent-links',m,r))
 for k in ('bg','which','new'):v[k]=pub[k]
 return v
@torch.no_grad()
def infer_generic(data,ms,chunk=BATCH):
 n=len(data['x']);result=defaultdict(list);times=[]
 for k,net in ms.items():
  out=defaultdict(list);t=sync()
  for i in range(0,n,chunk):
   b=tensor({h:a[i:i+chunk]for h,a in data.items()})
   v=dec(forward(net,b))
   for field,y in v.items():
    if field!='pair':out[field].append(y)
  for field,yp in out.items():result[field].append(cpu(torch.cat(yp)))
  times.append(sync()-t)
 z={k:np.stack(v)for k,v in result.items()}
 assert all(np.isfinite(v).all()for v in z.values())
 return dict(models=np.array(list(ms)),seconds=np.array(times),**z)
def unit(cold):
 cfg=codecheck('freeze');ns=cfg['ns']
 setup();start=sync()
 ms=models('pretrain',ns,[1024])
 td=sync()-start
 hashes=emit_roles('main',ms,cold)
 snap=dict(at=now(),files=hashes,model_load=td,gpu=gpu())
 if cold:
  assert hashes==js(X/'roles-main.json')['files']
  if not ARC:put('roles-replay.json',snap)
 else:put('roles-main.json',snap)
 print('roles',now(),len(hashes),td)
@torch.no_grad()
def generic(cold):
 cfg=codecheck('freeze');gate=codecheck('analysis-gate')
 setup();t=sync()
 f=path('generic-public','analysis')
 assert gate['public']==fh(f)
 p=load(f)
 assert set(p)=={'bg','which','new'}|{m+k for m in 'RIM'for k in ('x','y','parent','col')}
 ms={arm+str(j):encoder('pretrain',j,arm).eval()for j in range(cfg['ns'])for arm in 'FG'}
 dt=sync()-t
 t=time.monotonic();jobs=[(m,mode)for m in PREFIX for mode in MODES]
 # Do not carry a hidden state, inferred role or prefix normalization across jobs.
 if cold:jobs=jobs[::-1]
 info={};controls0={}
 for i,(m,mode)in enumerate(jobs):
  f=path('outputs/analysis',panel(m,mode));rows=exam_inputs(p,m,mode)
  if cold or not block(f):
   z=infer_generic(rows,ms)
   if cold:
    a=load(f)
    assert a.keys()==z.keys()and all(np.array_equal(z[k],a[k])for k in z if k!='seconds')
   else:save(f,z,input=gate['public'])
  info[f.stem]=block(f)['hash']
  progress('analysis-'+str(cold),i+1,len(jobs),t)
 if cold:
  assert info==js(X/'generic-main.json')['files']
 else:
  for k,net in ms.items():controls0[k]=controls(net,adapter(int(k[1])))
 if not ARC:put(('generic-cold'if cold else 'generic-main')+'.json',dict(files=info,at=now(),gpu=gpu(),elapsed=time.monotonic()-t,load_s=dt,permutation=controls0))
 print('analysis',now(),len(info),gpu())
def main():
 replay=sys.argv[1]=='cold'
 if replay:codecheck('submission')
 for trial in sys.argv[2:]:
  with job('infer-'+sys.argv[1]+'-'+trial):
   (unit if trial=='target'else generic)(replay)
if __name__=='__main__':main()
