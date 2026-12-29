"""Second dose for development only, including same opener diagnostics."""
from calibrate import *
import calibrate
A=[('archive',0,58000),('fast',260,107000),('deep',769,132000),('suffix',1859,132000)]
def trial(tag):
    code=types.FunctionType(speed2.__code__,dict(vars(calibrate),variants=lambda:A))
    # same executable, distinct raw and export destinations
    body=inspect.getsource(speed2).replace('/curve/','/match/').replace('_CURVE.csv','_MATCH.csv')
    exec(body,code.__globals__)
    code.__globals__['speed2'](tag,2)
if __name__=='__main__':
    import inspect
    trial('next')
