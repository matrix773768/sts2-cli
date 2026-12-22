"""Integrity-bound readback in the original, trusted local project. No writes to archives or optimization."""
from base import *
import offline
def before():
 offline.verify()
 a=codecheck('freeze');b=codecheck('submission')
 root=js(X/'baseline.json')
 assert fh(D/'native/engine.dll')==root['parent_dll']
 for k,v in a['models'].items():assert (D/k).resolve().is_relative_to(D)and fh(D/k)==v
 for k,v in root['protection']['files'].items():
  if k.startswith('sts2-rep/docs/grm-reuse-2/'):assert fh(W/k)==v
 for k,v in js(P/'MANIFEST.json')['local'].items():
  if k.endswith('.py'):assert fh(P/k)==v[1]
 return a,b
def test_cpu(cfg,seal,all0):
 from answer import entries,evaluate,same
 from examiner import independent,verify_dispatch
 affected=0
 for c in names('main')[:None if all0 else 1]:
  f=path('pred/main',c);assert seal['main'][c]==fh(f)
  z=load(f)
  same(z,evaluate('main',c,entries('main',c),128,True))
  p=load(path('public',c));v=load(path('private',c));scores=load(path('scores/main',c))
  assert fh(path('private',c))==codecheck('issued-main')['world'][c]['private']
  answers,cost=independent(v,p,z,'main')
  assert np.array_equal(answers,scores['table'])and verify_dispatch(p,z)[1]==cost.sum()
  affected+=len(z['id'])*len(z['arms'])
 print('CPU restored and audited',affected)
def test_gpu(cfg,seal,all0):
 from inference import models,setup,infer,exam_inputs,infer_generic,encoder,MODES,panel
 setup()
 ns=cfg['ns'];ms=models('pretrain',ns,[1024])
 total=0
 for c in names('main')[:None if all0 else 1]:
  p=load(path('public',c));z=infer(p,ms);b=load(path('roles/main',c))
  assert fh(path('roles/main',c))==js(X/'roles-main.json')['files'][c]
  assert all(np.array_equal(z[k],b[k])for k in z if k!='timing')
  total+=len(z['id'])
 p=load(path('generic-public','analysis'))
 nets={a+str(i):encoder('pretrain',i,a).eval()for i in range(ns)for a in 'FG'}
 rows=0
 for m,mode in (itertools.product(PREFIX,MODES)if all0 else [(24,'R')]):
  f=path('outputs/analysis',panel(m,mode))
  assert fh(f)==seal['qa'][f.stem]
  z=infer_generic(exam_inputs(p,m,mode),nets);a=load(f)
  assert all(np.array_equal(z[k],a[k])for k in a if k!='seconds')
  rows+=len(p['bg'])
 print('GPU restored',total,'target tasks and',rows,'generic views')
if __name__=='__main__':
 assert len(sys.argv)in (2,3)and (len(sys.argv)==2 or sys.argv[2]=='--full')
 {'cpu':test_cpu,'gpu':test_gpu}[sys.argv[1]](*before(),len(sys.argv)>2)
