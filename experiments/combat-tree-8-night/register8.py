"""Identity-only pedigree, never load earlier combat archives. Disjoint whole-world uses."""
from night8 import *
import sourceeb as hist,identity1 as ids
def compute():
    verify()
    sealed=read(PANEL/'closed.json')
    for f in ('registry.json','extra.json'):assert digest(PANEL/f)==sealed['private'][f][1]
    registry=read(PANEL/'registry.json')
    assert digest(PANEL.parent/'reserved.json')==sealed['sidecars']['reserved.json'][1]
    assert read(PANEL.parent/'reserved.json')['worlds']==registry['plan']
    assert digest(hist.BITS)==read(hist.GATE)['file']['hash']==read(PANEL/'extra.json')['sources'][0]['pins']['occupancy']
    bits=hist.BITS.read_bytes()
    deny,_=ids.audit_deny(registry,LOG/'combat-night-20261224/run01/roles.gz')
    assert all(digest(LOG/n/'run01/closed.json')==sig for n,sig in hist.PINS.items())
    for z in registry['plan']:deny.update(ids.four(z))
    marks=[('dev',192),('fixed',512),('natural',128),('reserve',128)]
    seen=set();blocked=Counter();groups={};j=0
    for key,n in marks:
        rows=[]
        while len(rows)<n:
            x=sha(f'tree8/v1/worlds/{j}'.encode());j+=1
            z=ids.remap(3620000000+int(x[:16],16)%12000000)
            f=ids.four(z)
            if len(f)!=4 or f&seen or f&deny:blocked['alias']+=1;continue
            if any(v<2**21 or hist.occupied(bits,v)for v in (z['seed'],z['low32'])):blocked['historic']+=1;continue
            seen|=f
            rows.append(z)
        groups[key]=rows
    assert len(seen)==4*sum(n for k,n in marks) and not seen&deny
    return dict(start=digest(OUT/'start.json'),parent=digest(PANEL/'closed.json'),oldAliases=len(deny),role_sizes=marks,
        distinct=len(seen)//4,checked=j,excluded=blocked,worlds=groups,
        use='dev unrestricted research, fixed independent P2 acquisition only, natural blind pairs only, reserve never used by default')
if __name__=='__main__':
    v=compute()
    key=save('registry.json',v)
    write(OUT.parent/'reserved.json',dict(sha=key,worlds=v['worlds'],plan=v['use']))
    info('registered',v['role_sizes'],v['excluded'],key)
