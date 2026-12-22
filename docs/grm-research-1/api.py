"""Public instruction set. No solutions, templates, or split lookup in this module."""
from typing import NamedTuple
class Question(NamedTuple):
    a:int  # score entity
    b:int  # other score entity, -1 when absent
    c:int  # requirement entity
    r:int  # relation
    g:int  # constraint
    d:int  # domain
    f:int  # reduction
FIELDS=tuple('u%d'%i for i in range(12))+('hits','on','extra','armor','cost','spare')
OP=('STOP','LOOK')+FIELDS+('strength','energy','target','+','-','*','Z','le','ge','SET','KEEP','MAX','MIN','SUM','COPY','TURN')
NUM=len(OP)
CODE={k:i for i,k in enumerate(OP)}
STOP=0
LOOK=1
WIDTH=64
LIMIT=20
MAX_N=7
MAX_WORK=48000
EMPTY=-2147483648
ERROR=EMPTY+1
REL=('primary','joint','net','positive','independent','priority')
GUARD=('free','afford','cover','both')
DOMAIN=('one','pack')
RED=('max','min','sum','range')
SIZE=(23,23,23,6,4,2,4)
def words(z):
    return ' '.join(OP[i] for i in z)
def as_public(q):
    """Opaque property identifiers. No world numeric fields are encoded in the neural net.
    Executable bytecode may reference three public constants and all hidden raw fields."""
    assert len(q)==7
    return tuple(int(i) if i!=-1 else 22 for i in q)

def interact(emit,q,signal):
    # emit(q,prefix,observation) is free to ignore prefix. No outcome feedback.
    code=[]
    obs=2
    for _ in range(WIDTH):
        a=int(emit(q,tuple(code),obs))
        code.append(a)
        if a==LOOK:
            obs=int(signal)
        elif a==STOP or not 0<=a<NUM:
            break
    return tuple(code)
