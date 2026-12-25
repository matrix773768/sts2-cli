from base import *
from metrics import *
from bounds import Slime
from compile import compile_fast
def high():
    d=K/'build';file=d/'precise.rs'
    put(file,(X/'slime.rs').read_bytes().replace(b'1<<34',b'1<<78'))
    if not (d/'s3').exists():compile_fast('s3',str(file.with_suffix('')))
    lab=Slime('s3')
    for t in (7,10,13):
        st=tick(lab.p)
        a=lab.query(t,(12,33,8,0,0),mode=1)
        put(K/f'results/s3/{t}.json',dict(v=[str(v)for v in a],d=t,**elapsed(st,lab.p)))
        print(t,a[1]-a[0],(a[1]-a[0])/2**78,elapsed(st,lab.p),flush=True)
    lab.close()
if __name__=='__main__':high()
