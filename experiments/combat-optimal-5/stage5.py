"""Pre-combat prefixes for authorized rows. Never export a suffix."""
from trial import *
def stage(group):
    assert group in ['dev','transfer']
    if group=='transfer':assert (J/'coverage/expand-lock.json').exists()
    sys.path.insert(0,str(R/'experiments/combat-kernel-1'))
    import common25 as c
    lab=Probe(); cache={}
    s=split()
    for p in sorted((J/'coverage'/group).glob('*.gz')):
        safe();z=read(p);x=z['source'];w=z['row']['world_key'];assert s[w]==group
        dest=J/f'coverage/{group}-prefix/{p.name}'
        if dest.exists():continue
        if w not in cache:cache[w]=c.xp.getdata(x)
        a=c.bound(z['row'],cache[w],x)
        assert a['hash']==z['prefix']
        pb=dict(seed=a['seed'],prefix=a['prefix'],init=True)
        f=lab(**pb)[0]
        assert f['board']==z['init']['board']and f['deck']==z['init']['deck']
        store(dest,pb)
    lab.close();print(group,len(cache),now())
if __name__=='__main__':stage(sys.argv[1])
