"""Normalize NumPy scalars at the JSON writer only. Keep the locked extra reader intact."""
import certainty10 as src
from lab10 import log,verify
def emit(path,obj):
    if not isinstance(obj,dict):return log(path,obj)
    log(path,{k:int(v) if isinstance(v,src.np.integer)else v for k,v in obj.items()})
if __name__=='__main__':
    verify('EXTRA')
    src.log=emit
    src.check()
