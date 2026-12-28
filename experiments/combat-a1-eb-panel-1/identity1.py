"""Read-only cross-check. Rebuild reservations without calling queue(), identity() or prepare()."""
from siteeb import *
from struct import unpack_from
import re
def remap(seed):
    # Native spelling for the allowed integral input domain. XXH64 with seed=0, <32 bytes.
    assert type(seed) is int and 0<=seed<2**32
    label=('INFRA3A'+str(seed)).replace('I','1')
    buf=label.encode('ascii');assert len(buf)<32
    mask=(1<<64)-1
    def turn(x,n):
        lo=x&mask
        return ((lo<<n)|(lo>>(64-n)))&mask
    a,b,c,d,e=(0x9E3779B185EBCA87,0xC2B2AE3D27D4EB4F,0x165667B19E3779F9,0x85EBCA77C2B2AE63,0x27D4EB2F165667C5)
    h=e+len(buf);cursor=0
    for j in range(len(buf)//8):
        word,=unpack_from('<Q',buf,cursor);cursor+=8
        h=(turn(h^(a*turn(word*b,31)),27)*a+d)&mask
    if len(buf)-cursor>=4:
        word,=unpack_from('<I',buf,cursor);cursor+=4
        h=(turn(h^(a*word),23)*b+c)&mask
    for byte in buf[cursor:]:h=turn(h^(byte*e),11)*a&mask
    for shift,prime in ((33,b),(29,c),(32,1)):h=((h^(h>>shift))*prime)&mask
    return dict(seed=seed,canon=label,master=str(h),low32=h%(2**32))
def four(r):
    return set(map(str,(r['seed'],r['master'],r['low32'],r['canon'])))
def anonymous(r):return hashlib.sha256(r['master'].encode()).hexdigest()[:16]
def audit_deny(reg,role_file):
    blocked={'5786','24978','24986'}
    assert digest(role_file)==reg['pins']['roles']
    for group in read(role_file).values():
        for record in group:blocked.update(map(str,record[2:]))
    before=LOG/'combat-optimal-5/run01/exclude.gz'
    assert digest(before)==reg['pins']['optimal5']
    for v in read(before):
        blocked.add(str(v))
        if str(v).isdigit()and int(v)<2**32:blocked.update(four(remap(int(v))))
    for s in range(4294920000,4294936000):blocked.update(four(remap(s)))
    route=ROOT/'experiments/outer-route-p2/results/exclude.csv'
    assert digest(route)==reg['pins']['route']
    for r in table(route):blocked.update(str(v) for v in r.values()if str(v).isdigit())
    prev=read(native.TREE/'registry.json')['plan']
    students=read(LOG/'combat-nnue-5/run01/native-registry.gz')['rows']
    for r in prev+students:
        assert four(remap(r['seed']))==four(r)
        blocked.update(four(r))
    appendix=get('extra.json')
    assert digest(OUT/'extra.json')==reg['pins']['extra']
    for x in appendix['seeds']:blocked.update(four(remap(x)))
    blocked.update(appendix['aliases'])
    assert len(blocked)==reg['n_denied']and sha(raw(sorted(blocked)))==reg['denied']
    return blocked,prev
def reservations(reg,role_file):
    blocked,prior=audit_deny(reg,role_file)
    plan=reg['plan'];assert len(plan)==2048
    seen=set();tags={anonymous(t)for t in prior}
    freq=Counter()
    i=0
    for j in range(131072):
        key=f"a1-eb-v1/candidate/{j}".encode()
        s=3560000000+int.from_bytes(hashlib.sha256(key).digest()[:8],'big')%10000000
        r=remap(s);a=four(r);tag=anonymous(r)
        if len(a)!=4:freq['within']+=1
        elif blocked&a:freq['denied']+=1
        elif a&seen or tag in tags:freq['reserved']+=1
        else:
            assert plan[i]==dict(index=i,**r)
            seen|=a;tags.add(tag);i+=1
        if i==len(plan):break
    assert i==2048 and len(seen)==8192 and not blocked&seen and len(tags)==2112
    assert not {r['donor']for r in panel.old()}&{anonymous(r)for r in plan}
    assert sum(freq.values())+i==j+1
    return dict(examined=j+1,conflicts=freq,reserved=i,fields=len(seen),banned=len(blocked),
                old_overlap=0,historical_overlap=0,internal_overlap=0)
