"""Declare all role ranges including unconsumed candidates before any observation."""
from bv import *
from od_ids import reserve,canon
def main():
    safe()
    spec=protect()
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==BASE
    sources={}
    for line in (H/'SHA256SUMS').read_text().splitlines():
        h,n=line.split();assert digest(H/n)==h;sources[n]=h
    paths={}
    prior=[]
    for d,n in [(od.Y,2088),(OR,2064),(P2,1024)]:
        com=E.with_name(d.parent.name)/'results'
        if d==od.Y:assert digest(d/'closed.json')==load(com/'receipt.json')['closed']
        else:assert load(d/'closed.json')==load(com/'closed.json')
        p=d/'reservation.json';z=load(p)['reserved']
        assert len(z)==n and all(canon(r['seed'])==r for r in z)
        assert {r['seed'] for r in z}=={int(r['seed']) for r in readcsv(com/'exclude.csv')}
        prior+=z
        for f in [p,d/'closed.json']:paths[f.relative_to(A).as_posix()]=digest(f)
    m14=ROOT/'outer-replay-14/main'
    library=ROOT/'outer-diversity-1/main'
    assert digest(m14/'closed.json')=='20a70d2cba0f8b660a78034c5325ba91a3fb5f83eb29af6a6814cd1ad57cd734'
    assert digest(library/'closed.json')==load(E.with_name('outer-diversity-1')/'results/archive.json')['closed']['sha256']
    ref=load(library/'closed.json')['index']
    assert digest(A/ref['path'])==ref['sha256']
    cfg=E.with_name('outer-replay-14')/'results/protocol.json'
    assert load(od.Y/'lock.json')['cold']==digest(od.Y/'cold.json')
    init={}
    for s in load(cfg)['cfg']['seeds']:
        f=m14/f'fits/full/{s}-B/4499.pt'
        step=load(f.with_name('complete.json'))['checks'][-1]
        h=digest(f);w=step['observations'][1]['weight']
        assert step['file']==h and step['step']==4499
        cold=load(od.Y/'cold.json')['tests'][f'D/{s}']
        assert cold['hash']==w and not cold['different']
        init[str(s)]=dict(source=f.relative_to(A).as_posix(),file=h,ema=w)
    for p in (m14/'closed.json',library/'closed.json',od.Y/'cold.json',od.Y/'stop-after-deploy.json'):
        paths[p.relative_to(A).as_posix()]=digest(p)
    put(U/'prior.json',dict(reserved=prior))
    # New independent role ranges. Membership fixed now, selected prefix lengths locked after pilots.
    reserve(U,'BV8-20261219-v2',dict(engineering=(2021100000,128),dev=(2021110000,512),
        training=(2021120000,16384),panel=(2021150000,768),diagnostic=(2021160000,256),
        confirm=(2021200000,3072),regret=(2021210000,128)),U/'prior.json')
    r=load(U/'reservation.json')
    for k in ('seed','low32','master','canon'):
        assert {x[k] for x in prior}.isdisjoint(x[k] for x in r['reserved'])
    writecsv(OUT/'exclude.csv',r['reserved'])
    put(OUT/'registration.json',dict(base=BASE,time=stamp(),clock=load(U/'start.json'),arm=spec['id'],
        attachment=sources,parents=paths,warm=init,protocol=digest(cfg),reserved=digest(U/'reservation.json'),
        excluded=r['prior'],extra=len(prior),learn=None,
        domains={k:[len(z),sig(z)] for k,z in r['roles'].items()},
        transfer='RP9 V7 through RP12 representation, full RP14-D EMA step 4499, no earlier outcome imported',
        experiments=['L','F','P','T'],primary='P-L',mechanism='P-F',threshold=.5))
    print('registered',stamp(),init,flush=True)
if __name__=='__main__':main()
