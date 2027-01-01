"""One fresh, fenced process per set of diagnostic worlds."""
from decision11 import *
if __name__=='__main__':
    verify('DIAG')
    name=sys.argv[1]
    seq=read(W/'diff_selection.gz')
    if name=='extra64':producer.produce(name,seq['more'],64,8,*map(int,sys.argv[2:]))
    elif name=='swing':producer.produce(name,seq['seq'],8,7,*map(int,sys.argv[2:]))
    else:raise ValueError(name)
