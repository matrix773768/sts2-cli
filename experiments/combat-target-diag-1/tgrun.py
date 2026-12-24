"""Run only explicitly named readout stages within one metered job. No branch selection."""
from pobase import *
def run(*steps):
 import importlib,gc
 gc.disable()
 for it in steps:
  name,*params=it.split(',')
  assert name in ('tgcase','tgstats','tgverify','tgbind','tgsuite','phase','catalog','tgprice')
  check();t=clock();print('start',it,now())
  event('readout',module=name,params=params)
  module=importlib.import_module(name)
  assert Path(module.__file__).parent==HERE
  module.run(*params);gc.collect();print('end',it,now(),round(clock()-t,2))
