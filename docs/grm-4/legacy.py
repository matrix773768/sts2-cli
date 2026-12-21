"""Separate process, parent imports audited and read only, all caches under GRM-4."""
from base4 import *
import types,base4
def legacy():
 mod=types.ModuleType('base')
 for k in dir(base4):
  if not k.startswith('_'):setattr(mod,k,getattr(base4,k))
 def closed(*a,**kw):raise PermissionError('parent immutable')
 mod.X=P;mod.OUT=A3;mod.D=W/'GRM-DIAG-1'
 mod.put=mod.savearr=mod.log=mod.tab=mod.job=closed
 sys.modules['base']=mod
 sys.path.insert(0,str(P));os.chdir(P)
 import concrete as c
 import answer as a
 rows=[];ticks=[]
 orig=loadtab('p0_basis')
 for part in ['V','NV','H','Z','R']:
  x=c.inputs(part)
  for s in SEEDS:
   net=c.frozen(s)
   out=c.concrete_query(net,part,x)
   with np.load(ARCH/f'answers/{part}/P{s}_0.npz')as z:
    assert set(z)==set(out)
    for k,v in out.items():assert v.tobytes()==z[k].tobytes()
   if part!='NV':
    q,own,power,side=net.action(x)
    out.update(q=c.old.array(q),own=c.old.array(own),b8=out['on'][:,4]>=.5)
   else:out.update(classified=out['prob']>=.5)
   h=sig({k:sha(v.tobytes())for k,v in out.items()})
   assert h==next(r['output']for r in orig if r['seed']==str(s)and r['panel']==part)
   rows.append(dict(panel=part,seed=s,roots=len(next(iter(out.values()))),digest=h))
  print(now(),part)
 info,seeds=a.codeinfo(False)
 for d in DIMS:
  m,e,r=a.loadcode(info,seeds,d)
  ids,ref=a.scores(False,d,'single')
  z=a.arr(r[ids]);assert z.tobytes()==ref.tobytes()
  ticks.append(dict(dim=d,cases=len(ids),entries=z.size,digest=sha(z.tobytes())))
  print(now(),d)
 os.chdir(X);tab('p0',rows);tab('single',ticks)
if __name__=='__main__':
 with job('legacy'):legacy()
