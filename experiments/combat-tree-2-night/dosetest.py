"""D1 single action pressure test. No external condition crosses the planning interface."""
from acidplay import *
from orchard import send
import struct,statistics,math
KEYS='2593,31834,14785,30793,32570,12842,25185'
def grid():
    return dict(All=land(3,0,1,g=0),First=land(3,0,1),Class=replace(land(3,0,1),por=16384303),Grid=replace(land(3,0,1),por=32768303))
def run(dst='dose1',keys=KEYS):
    w=setup56();data=panel()
    tag='v57'
    spec=dict(tag=tag,keys=keys,arms={k:asdict(v)for k,v in grid().items()},action=82,source=pin(HOME/'dosetest.py'))
    keep(dst+'/plan.json',spec)
    with service(tag)as h:
        for j,k in enumerate(keys.split(',')):
            g=admit(data[k]['frame']);r=dict(code=g.code,state=g.init)
            am=list(grid())
            for a in am[j%4:]+am[:j%4]:
                guard()
                file=f'{dst}/{k}-{a}.gz'
                if (OUT/file).exists():continue
                cf=grid()[a]
                def req(flags=0):return send(h,'vine',r,*cf.vec(512+flags),0,0,*g.init)
                scans=[req()['XA'][0]for _ in range(2)]
                v=req(2)
                scans+= [v['XA'][0]]
                assert len(set((p[1],p[2],p[3])for p in scans))==1
                save(file,dict(data=v,scans=scans))
                print(k,a,scans[-1][1]/1e9,scans[-1][2],round(min(t[0]for t in scans)/1e6,2),flush=True)
def report(dst='dose1',label='DOSE'):
    d=get(dst+'/plan.json');rows=[]
    for k in d['keys'].split(','):
        p=get(dst+'/'+k+'-All.gz')['data']['XB'];ref={a[0]:a[2]for a in p}
        assert sorted(ref)==list(range(16038))
        base=None
        for arm in d['arms']:
            h=get(dst+'/'+k+'-'+arm+'.gz');v=h['data']
            scans=h['scans'];a=v['XB']
            assert len(a)==16038 and set(ref)==set(q[0]for q in a)
            assert {struct.unpack('<d',struct.pack('<Q',q[3]))[0]for q in a}=={1/16038}
            assert all(q[2]==ref[q[1]] for q in a)
            err=[(q[2]-ref[q[0]])/1e9 for q in a]
            quoted=statistics.mean(q[2]for q in a)/1e9
            assert abs(scans[0][1]/1e9-quoted)<1e-8
            m=statistics.median(q[0]for q in scans)/1e6
            if arm=='All':base=m
            sources=set(q[1]for q in a);j=len(sources)
            assert scans[0][2]==j+1 and scans[0][3]==16038-j
            rows.append(dict(rank=k,arm=arm,atoms=len(a),sources=j,filled=1-j/16038,quote=quoted,
                error=statistics.mean(err),MAE=statistics.mean(map(abs,err)),maxerr=max(map(abs,err)),
                runs=len(scans),ms=m,speed=base/m,distinctAttack=len({i//486 for i in sources}),
                distinctSkill=len({i//18%27 for i in sources}),distinctPower=len({i%18 for i in sources})))
    table(label+'.csv',rows)
    print(len(rows))
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
