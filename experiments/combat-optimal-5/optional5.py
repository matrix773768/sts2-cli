"""Optional timing both before and after generation. Preserve the old
forced-activation and forced-play study unchanged."""
from blade5 import *
import inspect,blade5
def optionalized():
    ns=vars(blade5).copy()
    src=inspect.getsource(handoff)
    src=src.replace('if blade and rule is not None:', 'if blade and rng and rng.randrange(4)!=0:blade=[]\n        if blade and rule is not None:')
    src=src.replace('must=[88,89,90,93]if s[41]else [1+4*slot]', 'must=[]')
    assert src!=inspect.getsource(handoff)
    exec(src,ns)
    exec(inspect.getsource(trials).replace('500,5100','139400,180000'),ns)
    return ns
if __name__=='__main__':
    if sys.argv[1]=='test':optionalized()['trials'](*sys.argv[2:4],int(sys.argv[4]))
