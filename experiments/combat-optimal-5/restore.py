"""Only restored combat observations, never outcomes, leave the panel adapter."""
from opt import *
def load(which):
    if which=='transfer':assert (J/'search-freeze.json').exists()
    assert which in ('dev','transfer')
    g=split();assert hashfile(J/'split.gz')==lockread()['initial']['donor_split_hash']
    rows=[r for r in panel()if g[r['world_key']]==which]
    assert not os.environ.get('OPTIMAL_4')
    sys.path.insert(0,str(R/'experiments/combat-kernel-1'))
    import common25 as c,bench25 as bb
    c.K=c.DL=bb.K=J
    path=J/f'hosts/survey-{time.time_ns()}'
    c.prep(path,read(K2/'build/h2/meta.json')['binary'],dict(adapter='natural-prefix-only'))
    c.boot(path);xp=c.xp
    pool=read(POOL/'map.gz')
    assert hashfile(POOL/'map.gz')==read(POOL/'done.json')['donors']
    for r in rows:
        p=J/f'coverage/{which}'/(r['rank']+'.gz')
        if p.exists():continue
        m=r['world_key'];x=pool[m];j=int(r['j'])
        src=xp.getdata(x)
        assert c.nf.canon(src['seed'])['master']==m
        b=c.bound(r,src,x)
        event=c.eng.cut(b,dict(bb.config('P'),nframes=True))['world']
        v=event['audit_root_public']
        assert v['board']['hp']==b['entry']and v['deck']==b['public']['deck']
        obs=dict(row=r,source=x,entry=b['entry'],prefix=b['hash'],steps=len(b['prefix']),init=v)
        store(p,obs)
        if r is rows[0]:print(list(v),list(v['board']),str(v['deck'][0])[:350],flush=True)
    print(which,len(rows),now(),flush=True)
if __name__=='__main__':load(sys.argv[1])
