from pobase import *
def run(tag,build):
 import polab,inspect
 p=Q/'host'/tag
 polab.prepare(p,build,tag);polab.boot(p)
 lab=polab.live.nv.LAB
 import act2_proof,live_runtime,native22
 for f,m in dict(bridge=type(lab.bridge),lab=type(lab),act2=act2_proof,live=live_runtime,nv=native22).items():
  print(f,inspect.getfile(m));put(p/(f+'.py'),inspect.getsource(m))
 print(lab.bridge.__dict__.keys())
 print({k:str(type(v)) for k,v in lab.__dict__.items() if 'lane'in k or 'proof'in k or 'cal'in k})
 for i,m in enumerate(type(lab).__mro__[1:]):
  if m is not object:
   put(p/('l'+str(i)+'.py'),inspect.getsource(m))
 for i,m in enumerate(type(lab.bridge).__mro__[1:]):
  if m is not object:put(p/('b'+str(i)+'.py'),inspect.getsource(m))
 put(p/'mrs.txt',str(type(lab).__mro__)+' '+str(type(lab.bridge).__mro__)+' '+str(lab.__dict__.keys()))
 print('method',lab.run.__module__,lab.run.__qualname__)
 put(p/'run.py',inspect.getsource(lab.run))
