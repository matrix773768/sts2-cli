"""Supplementary reachability on the original *development* starts only.
No success can amend the version or coverage counts frozen at 07:18."""
import attain5 as att
from attain5 import *
DESIGN={5938:(4,5,58000000),14170:(4,8,156000000),32337:(4,7,90000000),19929:(6,7,99000000),5946:(5,6,208000000),932:(4,7,290000000)}
def real_case(key):
    assert key.startswith('fixed-')
    k=int(key[6:])
    assert k in DESIGN
    [v]=[r for r in csv.DictReader((DOC/'REAL-BOUNDS.csv').open())if r['rank']==str(k)]
    assert v['domain']=='dev'and v['proof']=='interval'and v['contract']=='fixed'
    return real(k),0,'nxp',[Path(v['lo_source']).parts[1]]
def go(k):
    h,t,limit=DESIGN[k]
    if left()<=4150:return
    # Reuse the checked layer under its original numerical key.
    att.material=lambda key:real_case('fixed-'+key)
    r=att.trial(str(k),h,t,limit,2490000)
    if r and 'exact'in r:
        m=Machine('m40b',A/str(k)/f'{h}-{t}');g=Game(real(k))
        try:z=proof5.audit(m,g,g.init,t,0,3000000,'choice.txt')
        finally:m.close()
        assert z['value']==r['lo']
        store(A/str(k)/'confirm.json',dict(value=z,version='m40b',at=now()))
if __name__=='__main__':
    for k in map(int,sys.argv[1:]):go(k)
