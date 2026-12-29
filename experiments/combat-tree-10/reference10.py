"""Independent P traces on remaining development bosses and elites."""
from scout10 import *
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
if __name__=='__main__':
    n,m=map(int,sys.argv[1:])
    assert 24<n<=192 and 1<=m<=4
    with ProcessPoolExecutor(max_workers=m,mp_context=get_context('spawn')) as pool:
        jobs=[pool.submit(main,n,range(24+i,n,m))for i in range(m)]
        for x in jobs:x.result()
