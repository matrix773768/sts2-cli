"""Namespace-isolated entrypoint. Keep the pinned code and its imports intact."""
import sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from foundation import *
import importlib.util
import control
def start():
 mode=sys.argv[-1];assert mode in ('go','resume')and sys.argv[1:]in [[mode],['child','produce',mode]]
 if sys.argv[1]!='child':
  control.__file__=__file__
  return control.supervise(['produce',mode])
 assert sys.stdin.readline().strip()=='begin'
 with writer():
  verify_pins()
  spec=importlib.util.spec_from_file_location('od1_production',HERE/'produce.py')
  production=importlib.util.module_from_spec(spec)
  sys.modules[spec.name]=production;spec.loader.exec_module(production)
  verify_stream=production.check_stream
  def isolated_registry():
   saved=list(sys.path)
   try:verify_stream()
   finally:
    sys.path[:]=saved
    temps();verify_pins()
  production.check_stream=isolated_registry
  if mode=='resume' and control.paused():put(U/'control.json',dict(at=now(),action='resume',request=read(U/'control.json')),replace=True)
  assert not control.paused()
  event('begin',argv=sys.argv[1:],dispatch=fh(HERE/'dispatch.py'),revision=fh(U/'release.json'))
  try:production.run(mode)
  except BaseException:
   event('halt',trace=traceback.format_exc());raise
  event('end',argv=sys.argv[1:])
if __name__=='__main__':sys.exit(start())
