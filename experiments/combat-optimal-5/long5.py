"""Repeat four negative development tests with a longer final horizon,
preserving the same earlier lower bound, then validate any new witness."""
from attainreal5 import *
import attaincheck5
HIGH={5938:7,19929:11,5946:9,932:10}
def work(k):
    h,old,limit=DESIGN[k]
    assert 'exact' not in read(A/str(k)/f'{h}-{old}/summary.json')
    att.material=lambda key:real_case('fixed-'+key)
    t=HIGH[k]
    while ram()[1]<9050000000 and left()>4000:time.sleep(12)
    if left()<4000:return
    r=att.trial(str(k),h,t,limit,2770000)
    if r and 'exact'in r:
        m=Machine('m40b',A/str(k)/f'{h}-{t}');g=Game(real(k))
        try:z=proof5.audit(m,g,g.init,t,0,2500000,'choice.txt')
        finally:m.close()
        assert z['value']==r['lo']
        store(A/str(k)/'confirm.json',dict(t=t,value=z,version='m40b',at=now()))
        attaincheck5.DESIGN[k]=(h,t,limit)
        attaincheck5.check(k)
if __name__=='__main__':
    for k in map(int,sys.argv[1:]):work(k)
