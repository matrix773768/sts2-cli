"""Second, larger reader for oversized policies. Keep full byte keys including
remaining turn/draw budget. Neither lookup nor solver ever sees native RNG."""
from replay5 import *
def verify(p):
    d=p.parent;x=read(p);v=x['case'];k=v['k'];t=v['depth']
    assert x['policy']==hashfile(d/'policy.txt')and v['frame']==sha(raw(real(k)))
    if (d/'native.gz').exists():return
    if x['status']=='reader-cap':
        f=d/'review.json'
        if not f.exists():
            m=Machine('m40b',d);g=Game(real(k))
            try:high=proof5.audit(m,g,g.init,t,0,2750000,'policy.txt')
            finally:m.close()
            store(f,high)
        x['audit']=read(f)
    a=x['audit']
    assert a['states']==x['boolean']['proof']and F(a['value'])>=F(v['lower'])
    source=inspect.getsource(ac.check)
    s='def check(k):\n'+source[source.index('    f=real(k)'):source.index('    with (d/')]
    s+="""    with (d/'policy.txt').open('rb')as inp:
        for line in inp:
            state,act=line.rsplit(b' ',1)
            assert state not in moves
            moves[state]=int(act)
"""
    s+=source[source.index('    assert len(moves)'):]
    s=s.replace('moves[(*s,remain,r)]',"moves[' '.join(map(str,(*s,remain,r))).encode()]").replace("x['exact']","x['audit']").replace("attaincheck5.py","reprice5.py")
    env=dict(vars(ac),d=d,x=x,t=t)
    exec(s,env)
    env['check'](k)
def work():
    for p in sorted(J.glob('relaxed/*/*/*/result.json')):
        if read(p)['status']in ('reader-cap','interval','equal'):
            while ram()[1]<11000000000 and left()>2550:time.sleep(7)
            if left()<2550:return
            verify(p)
def report():
    out=[]
    for p in sorted(J.glob('relaxed/*/*/*/result.json')):
        r=read(p);v=r['case']
        if r['status']not in ('interval','equal','reader-cap'):continue
        d=p.parent
        a=read(d/'review.json')if (d/'review.json').exists()else r['audit']
        z=read(d/'native.gz')
        assert z['run']==z['again']and hashfile(d/'policy.txt')==r['policy']
        out.append(dict(k=v['k'],h=v['h'],t=v['depth'],method=p.relative_to(J).parts[1],lo=v['lower'],price=a['value'],
            price_ms=a['cpu']/1e6,states=a['states'],source=p.relative_to(J).as_posix(),loss=z['run']['loss'],death=z['run']['dead']))
    sheet('REPRICE',out);print(len(out),now())
if __name__=='__main__':
    if sys.argv[1]=='go':work()
    if sys.argv[1]=='report':report()
