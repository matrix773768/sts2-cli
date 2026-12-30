"""Pilot-guided fixed-pair budgets. No opportunistic truncation after seeing outcomes."""
from pilotro import *
def trial(tag,label,counts,lane,total):
    check();ns=list(map(int,counts.split(',')))
    assert len(ns)==4
    with ExitStack()as ctx:
        hosts=[ctx.enter_context(closing(Client(tag)))for i in ns]
        with environment():
            for i,r in enumerate(roots('dev')):
                if i%int(total)!=int(lane):continue
                name=f'pair/{label}/'+r['key']+'.gz'
                if (OUT/name).exists():continue
                guard()
                ids=pairs(r);xx=[None]*4;order=list(range(4));random.Random(777+i//2).shuffle(order)
                if i%2:order.reverse()
                for v in order:
                    if i==int(lane):fixed(hosts[v],r,ids,2,v,241,i)
                    xx[v]=fixed(hosts[v],r,ids,ns[v],v,240,i)
                save(name,orjson.dumps(dict(r=r,ids=ids,order=order,samples=xx,tag=tag,n=ns)))
                if i%9==0:info(i,r['key'],[round(x['wall']/1e6)for x in xx])
if __name__=='__main__':
    if sys.argv[1]=='run':lanes(3,'part',*sys.argv[2:])
    else:trial(*sys.argv[2:])
