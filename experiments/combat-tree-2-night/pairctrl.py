"""Controlled DEV only. Natural transfer remains frozen. No combat outcome selection."""
from twofree import *
import gates8,itertools
def domain(n):
    w=projector();t=base()
    roles=get(LOG/t.access.NIGHT/'roles.gz')
    assert len(roles['do_not_open'])==4864
    denied={str(i)for group in roles.values()for row in group for i in row[2:]}
    for r in get('registry.json')['plan']:
        denied.update(map(str,[r['seed'],r['master'],r['low32']]))
    out=[]
    for z in itertools.islice(w.math5.masters('development'),9200,11000):
        seed=w.math5.seed(z,0,0)
        ident=gates8.identity(z)
        tags=set(map(str,[seed,z,ident['master'],ident['low32']]))
        if tags&denied:continue
        denied.update(tags)
        out.append(dict(seed=seed,init=True,control=dict(enc='LAGAVULIN_MATRIARCH_BOSS',remove=[0]*8,add=[['InfernalBlade',1],['InfernalBlade',1]])))
        if len(out)==n:return out
    raise ValueError('fixtures')
def check(folder='pair-dev',n='2',tag='v36'):
    w=projector()
    panels=domain(int(n))
    keep(folder+'/lock.json',dict(items=panels,tag=tag,phase='OPTIMAL-5 controlled DEV, encounter with Monster room flag',
          hash=pin(HOME/'pairctrl.py'),plan='two successive Blade+ then both when possible, opposite orders interleaved.'))
    seen=[];stats=Counter()
    with closing(gates8.Probe('g3'))as p,observe(tag)as u:
        for i,r in enumerate(panels):
            dest=f'{folder}/{i}.gz'
            if (OUT/dest).exists():continue
            guard()
            f,=p(**r)
            v=dict(inputs=r,frame=f,steps=[])
            try:
                g=dual(f)
                assert g.enemy==204 and sum(q['kind']=='InfernalBlade'for q in f['board']['hand'])==2
                s=g.init;blade=1+4*g.names.index('InfernalBlade+')
                targets=[]
                for j in range(8):
                    m=compare(w,g,s,f,u)
                    if j<2:
                        a=blade
                    elif s[27]:
                        a=min(k for k in m if 65<=k<=81)
                    else:
                        z=[q for q in ([88,93]if i%2==0 else [93,88])if q in m]
                        a=z[0]if z else 0
                    index=m[a]
                    q=dict(index=index,s=s,a=a,detail=f['detail'][index],choices=sorted(m));v['steps'].append(q)
                    f,=p(actions=[index]);q['frame']=f
                    s,c,b,d=advance(w,g,s,a,f,u)
                    q.update(paid=c,num=b,den=d)
                    if j<2:assert d==33 and b==1
                    if j==1:
                        targets=[s[139],s[385]];v['targets']=targets
                        assert all(targets)
                        stats['both']+=bool(s[386]);seen+=targets
                    if j==2:stats['second_first']+=int(a==93)
                    if not s or a==0:
                        if s:compare(w,g,s,f,u)
                        break
                v.update(ok=True)
                if i<3:print(i,targets,[q['a']for q in v['steps']],flush=True)
            except Exception:
                v.update(error=traceback.format_exc()[-1200:]);print(i,targets,str(v['steps'][-1]['detail'])if v['steps']else '',flush=True)
                raise
            finally:save(dest,v)
    print(len(seen),len(set(seen)),stats)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
