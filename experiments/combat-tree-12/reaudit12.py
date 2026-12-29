"""Cold read with the same verifier as b5. No search code in the process."""
import audit12 as base
from audit12 import *
import types
DIR=OUT/'repair'
def adapt(fn,**kw):
    return types.FunctionType(fn.__code__,dict(vars(base),OUT=DIR,**kw))
def cold(i,n,lock):
    return adapt(base.lane,review=adapt(base.review))(i,n,lock)
if __name__=='__main__':
    z=get('repair/freeze.json')
    assert z['parent']==digest(OUT/'freeze.json')
    assert z['binds']['plan']==PLAN and z['tag']=='b6'
    adapt(base.run,lane=cold,get=lambda k:read(DIR/k),save=lambda k,r:save('repair/'+k,r))(int(sys.argv[1]))
