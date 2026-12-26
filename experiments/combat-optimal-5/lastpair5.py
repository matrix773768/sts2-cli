"""Final isolated crossing study. Additional pairs must pass stress checks."""
import morepair5 as base
from morepair5 import *
A2=set(menu0(AP))-{'FiendFire','Thrash','Cinder'}
C2=set(WHITE)
def setup2():
    study.A0=whitepair5.A0=A2
    study.C0=whitepair5.C0=C2
    study.DOMAIN='lastpairs'
def extra():
    return sorted(set(itertools.product(A2,C2))-set(BASE)-set(new_jobs()))
if __name__=='__main__':
    setup2()
    if sys.argv[1]=='test':verify(*sys.argv[2:4],int(sys.argv[4]))
