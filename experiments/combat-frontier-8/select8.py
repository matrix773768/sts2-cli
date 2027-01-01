from roots8 import *
# Case.prefix is a digest, not the played prefix. Preserve both.
import roots8
def select(part):
    import inspect
    src=inspect.getsource(roster)
    src=src.replace('dict(**r,n=', 'dict(dict(r,starting=r["prefix"]),n=')
    ns=dict(vars(roots8));exec(src,ns);ns['roster'](part)
if __name__=='__main__':verify('COHORT');select(sys.argv[1])
