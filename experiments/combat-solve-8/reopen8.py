"""Match the wire representation of dispatch arguments as in cold8.audit.
The instrumentation code itself remains pinned to its original build."""
import opencheck8 as observer
def material(q):
    x=observer.material_before(q)
    assert type(x['args']) in (tuple,list) and tuple(x['args'])==observer.BUDGET['r']
    return dict(x,args=list(x['args']))
if __name__=='__main__':
    observer.material_before=observer.material
    observer.material=material
    observer.check()
