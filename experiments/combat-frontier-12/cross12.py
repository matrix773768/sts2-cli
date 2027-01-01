"""Four-cell experiment. A complete first regular decision including every internal stage."""
from runtime12 import *
def run(part='0',stride='1'):
    seal=read(W/'confirmed.json')
    for k,v in seal['code'].items():assert digest(E/k)==v
    guard()
    arms=['NB','BN']
    init(arms)
    with closing(connect())as host:
        for i,(r,b)in enumerate(read(W/'panels/hard.gz')):
            if i%int(stride)!=int(part):continue
            for arm in arms[::1-2*(i%2)]:
                p=W/f"cross/{arm}/{r['id']}.gz"
                if p.exists():continue
                guard(False)
                start=time.perf_counter_ns()
                x=play(host,b,arm)
                end=time.perf_counter_ns();x.update(inner7=x['wall'],outer7=end-start,wall=(end-start)/1e9)
                used=[e['arm']for e in a.details]
                assert all((q=='KB')==((arm=='NB')==(j==0)) for j,q in enumerate(used))
                save(p,dict(case=r,b=b,mode=arm,cfg=host.opts,result=x,offline=None,arms=used))
            if i%10< int(stride):print('cross',part,i,flush=True)
        assert not host.identity()['denied']
if __name__=='__main__':run(*sys.argv[1:])
