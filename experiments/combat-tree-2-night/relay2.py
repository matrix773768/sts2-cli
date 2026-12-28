"""Reproducible controlled prefixes. All choices before reveals use visible cards only."""
from hanging import *
import itertools
def disjoint(n,offset):
    w=register();t=base()
    roles=get(LOG/t.access.NIGHT/'roles.gz')
    assert len(roles['do_not_open'])==4864
    denied={str(i)for group in roles.values()for row in group for i in row[2:]}
    for r in get('registry.json')['plan']:
        denied.update(map(str,[r['seed'],r['master'],r['low32']]))
    denied.update(str(r['seed'])for r in get('pair-dev/lock.json')['items'])
    out=[]
    for z in itertools.islice(w.math5.masters('development'),offset,offset+1800):
        seed=w.math5.seed(z,0,0)
        ident=gates8.identity(z)
        tags=set(map(str,[seed,z,ident['master'],ident['low32']]))
        if tags&denied:continue
        denied.update(tags);out.append(seed)
        if len(out)==n:return out
    raise ValueError('fixtures')
def packet(n):
    return [dict(seed=seed,init=True,control=dict(enc='BYGONE_EFFIGY_ELITE',remove=[0]*8,
        add=[['Havoc',1],['NeowsFury',int(i%3==0)],['DefendIronclad',0]]))for i,seed in enumerate(disjoint(n,11400))]
def check(tag='v46',dst='relay',n='80'):
    ready48();w=register()
    items=packet(int(n))
    keep(dst+'/lock.json',dict(items=items,tag=tag,role='controlled Monster room, same enemy',hash=pin(HOME/'relay2.py'),
         script='If both Havoc in hand and Fury in ordinary public bag, fill discard with up to two non-Fury cards then Havoc. Alternate first skip, second skip, take all.'))
    totals=Counter();data=[]
    with closing(gates8.Probe('g3'))as pr,observe(tag)as u:
        for i,r in enumerate(items):
            file=dst+'/'+str(i)+'.gz'
            if not (OUT/file).exists():
                f,=pr(**r);g=begin(f);s=g.init
                assert g.enemy==120 and g.count[40]==g.count[20]==1
                assert len(f['deck'])==6
                steps=[];v=dict(index=i,init=f,steps=steps,eligible=0,choices=0,skip=0,take=0)
                def move(a):
                    nonlocal s,f
                    m=w.compare8(g,s,u,f)
                    assert a in m
                    rec=dict(before=s,a=a,native=m[a],choices=sorted(m));steps.append(rec)
                    nf,=pr(actions=[m[a]]);rec['frame']=nf
                    b,fee,num,den=w.edge8(g,s,a,u,f['board']['hp'],nf)
                    assert num==den and b
                    rec.update(after=b,paid=fee,num=num,den=den)
                    w.compare8(g,b,u,nf);s,f=b,nf
                try:
                    w.compare8(g,s,u,f)
                    if any(c['kind']=='NeowsFury'for c,n in f['board']['bag']):
                        v['eligible']=1
                        for _ in range(2):
                            allowed=[a for a in u.menu(g,s)if 1<=a<=64 and g.data[(a-1)//4][0]in(0,1,2)]
                            if not allowed:break
                            move(min(allowed,key=lambda a:(g.data[(a-1)//4][2],a)))
                        assert s[2]
                        move(1+4*next(j for j,x in enumerate(g.data)if x[0]==40))
                        assert s[290] and s[27]in (2,3)
                        while s[27]:
                            opts=u.menu(g,s)
                            v['choices']+=1
                            if v['choices']==1+i%3:
                                v['skip']+=1;move(81)
                            else:
                                v['take']+=1;move(min(q for q in opts if 65<=q<=80))
                        assert not s[290] and not s[30]
                        assert {c['kind']for c in f['board']['exhaust']}=={'NeowsFury'}
                        assert any(c['kind']=='Havoc'for c in f['board']['discard'])
                    v['ok']=True
                except Exception:
                    v.update(ok=False,error=traceback.format_exc()[-1150:]);print(i,v['error'],flush=True)
                save(file,v)
            v=get(file)
            assert v['ok'],i
            z={k:v[k]for k in ['index','eligible','choices','skip','take','ok']}
            data.append(dict(z,steps=len(v['steps'])))
            totals.update({k:x for k,x in z.items()if k!='index'})
    print(totals)
    table('RELAY.csv',data)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
