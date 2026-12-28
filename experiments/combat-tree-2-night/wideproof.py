"""Separate combinatorial enumerator for ten replacement draws, hand overflow and cold replays."""
from fullclock import *
from itertools import product
def inventory(src='lottery'):
    # Executable receipts, card sources and catalogue are independent checks.
    c=LOG/'combat-por-2/run01/build/guarded/simulation/crates/sts2-content/src/cards'
    root=c/'ironclad'
    spec=root/'specs.rs'
    names=re.findall(r'super::(\w+)::spec\(\)',spec.read_text('utf8').split('fn ironclad_combat_generatable_specs()')[1].split('\n}')[0])
    assert len(set(names))==len(names)==78
    pins={q.name:pin(q)for q in [spec,c/'colorless/jackpot.rs']}
    found=set()
    for name in names:
        path=root/(name+'.rs')
        cost,=re.findall(r'(?m)^ +cost: (-?\d+),',path.read_text('utf8'))
        if int(cost)==0:found.add(name.replace('_',''))
        pins[path.name]=pin(path)
    assert found=={name.lower().removesuffix('card')for name in get(src+'/prints.json')}
    return dict(source=pins,members=sorted(found),prints=pin(OUT/src/'prints.json'),nominal=10**3)
def prices(g,s,a,u,nf):
    k=(a-1)//4;assert k<16 and g.tags[k]==(253,0)
    c,w,t,d,ys=u.step(g,s,a)
    assert d==1000 and not c and not t and w==3
    m={name:1<<(5*g.names.index(name))for name in get('lottery/prints.json')}
    before=s[0]-(1<<(5*k));after=s[2]+(1<<(5*k))
    room=10-sum(before>>(5*j)&31 for j in range(len(g.data)))
    law=Counter()
    for q in product(m.values(),repeat=3):
        law[(before+sum(q[:room]),s[1],after+sum(q[room:]))]+=1
    assert len(law)==len(ys)
    for weight,state in ys:assert law.pop(state[:3])==weight
    assert not law
    z,c,b,d=advance(g,s,a,u,s[123],nf)
    assert z and 0<b<=6
    return z,c,b,d
def test(tag='w4',dst='proof55',n='256'):
    readyj();w=register()
    seq=get('lottery/lock.json')['items'][:int(n)]
    keep(dst+'/lock.json',dict(n=len(seq),tag=tag,policy='Play Jackpot, prioritize generated prints by assigned cycle. Resolve legal high-slot and low-slot fuel picks alternately.',**inventory()))
    with closing(gates8.Probe('g3'))as pr,observe(tag)as u:
        for i,r in enumerate(seq):
            path=dst+'/'+str(i)+'.gz'
            if (OUT/path).exists():continue
            base=get(f'lottery/{i}.gz')
            f,=pr(**r);assert f==base['initial']
            g=entry(f);s=g.init
            v=dict(steps=[],ok=False,played=[])
            try:
                for turn in range(11):
                    m=w.compare8(g,s,u,f)
                    if not turn:a=13;assert m[a]==base['index']
                    elif s[27]:a=sorted(m)[-1 if i%2 else 0]
                    else:
                        actions=[j for j in m if 1<=j<=64]
                        if not actions:break
                        a=min(actions,key=lambda j:(g.data[(j-1)//4][2],(j+7*i)%64))
                        v['played'].append(g.names[(a-1)//4])
                    q=dict(s=s,a=a,index=m[a],choices=sorted(m),detail=f['detail'][m[a]])
                    v['steps'].append(q)
                    f,=pr(actions=[m[a]]);q['frame']=f
                    if turn==0:
                        assert f==base['after'];s,c,b,d=prices(g,s,a,u,f)
                    else:s,c,b,d=advance(g,s,a,u,s[123],f)
                    q.update(paid=c,num=b,den=d)
                    if s is None:break
                v['ok']=True
            except Exception:v['error']=traceback.format_exc()[-960:];print(i,v['error'],flush=True)
            save(path,v)
            assert v['ok'],i
def readout(tag='w4',dst='proof55',title='JACKPOT'):
    readyj();w=register()
    seq=get('lottery/lock.json')['items']
    assert get(dst+'/lock.json')['n']==len(seq)==256
    seen=Counter();plays=Counter();controls=Counter();actual=[]
    with closing(gates8.Probe('g3'))as pr,observe(tag)as u:
        for i,r in enumerate(seq):
            v=get(f'{dst}/{i}.gz');assert v['ok'],i
            f=pr(**r,actions=[t['index']for t in v['steps']])
            assert f[0]==get(f'lottery/{i}.gz')['initial']
            assert f[1:]==[t['frame']for t in v['steps']]
            q=tuple(sorted(c['kind']for c in f[1]['board']['hand'][4:]))
            seen.update(q);controls.update([q]);plays.update(v['played'])
        family=fresh(NAT)
        for k in ['47_3','47_4','47_6']:
            src='clock55'if k=='47_6'else'wheel55'
            for a in ['Leaf','Tree','Rotate','Long']:
                v=get(f'{src}/{k}-{a}.gz');assert v['ok']
                g=entry(family[k]['frame']|v['facts'])
                triggers=0;high=0;num=[]
                for j,q in enumerate(v['steps']):
                    act=q['a']
                    if 1<=act<=64 and g.tags[(act-1)//4][0]==253 and q['den']==1000:
                        z,c,b,d=prices(g,tuple(q['s']),act,u,q['frame'])
                        assert list(z)==v['steps'][j+1]['s'] and b==q['num']
                        triggers+=1;num.append(b)
                    high+=act>=129
                actual.append(dict(key=k,arm=a,types=len(g.tags),commands=len(v['steps']),triggers=triggers,weight=sum(num),high=high,paid=v['paid'],won=int(v['won']),ms=v['whole']/1e6))
    print(len(controls),sum(seen.values()),plays,sum(q['commands']for q in actual))
    table(title+'-PLAY.csv',actual)
    table(title+'-PRINTS.csv',[dict(print=name,seen=seen[name],played=plays[name])for name in sorted(seen)])
    save(dst+'/verified.json',dict(multisets=len(controls),seen=seen,played=plays,native=actual))
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
