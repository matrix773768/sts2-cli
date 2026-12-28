"""Distinct DEV prefixes with Distraction in hand. Commands depend only on observed prints."""
from scatplay import *
def init(n):
    add=[[v,0]for v in ['Distraction','StrikeIronclad','DefendIronclad','Tremble']]
    seeds=disjoint(n,28500)
    for q in ['bundle-54','cut2','proof55','relay-end','duet','wash','lottery']:
        assert set(seeds).isdisjoint(v['seed']for v in get(q+'/lock.json').get('items',[]))
    return [dict(seed=k,init=True,control=dict(enc='TERROR_EEL_ELITE',remove=[0]*10,add=add))for k in seeds]
def run(dst='scattest',tag='v55b',n='384',label='SKILL-PREFIX'):
    w=ready();data=[];zs=init(int(n))
    keep(dst+'/lock.json',dict(items=zs,code=pin(HOME/'scattest.py'),tag=tag,
        policy='Distraction. If not shelved and index mod 3 differs from 2, play grant now. Lowest fuel index. End. Check fee expiration.'))
    with closing(gates8.Probe('g3'))as pr,observe(tag)as u:
        for i,r in enumerate(zs):
            guard();file=OUT/dst/(str(i)+'.gz')
            if not file.exists():
                f,=pr(**r);g=admit55(f);s=g.init
                steps=[];row=dict(i=i,ticket=0,name='',allowed=0,played=0,expiry=0,steps=0)
                v=dict(init=f,row=row,steps=steps,ok=False)
                def use(a):
                    nonlocal f,s
                    m=w.compare8(g,s,u,f);idx=m[a]
                    q=dict(a=a,s=s,index=idx);steps.append(q)
                    nf,=pr(actions=[idx]);q['frame']=nf
                    s,fee,b,d=w.edge8(g,s,a,u,s[123],nf)
                    assert s and 0<b<=d
                    q.update(num=b,den=d,paid=fee);f=nf
                    row['steps']+=1
                try:
                    use(17)
                    assert steps[0]['num']==1 and steps[0]['den']==27
                    ticket=s[139];name=pool()[ticket-179][0]
                    assert f['board']['hand'][-1]['kind']==name
                    row.update(ticket=ticket,name=name,allowed=int(ticket-83 not in scatter2.REFUSE))
                    m=w.compare8(g,s,u,f)
                    assert (88 in m)==bool(row['allowed'])
                    if row['allowed']and i%3!=2:
                        use(88);row['played']=1
                        if s[27]:
                            m=w.compare8(g,s,u,f);use(min(m))
                    assert not s[27]
                    use(0)
                    assert not s[41];w.compare8(g,s,u,f)
                    if not row['played']:
                        assert any(c['kind']==name and not c['cost_modifiers']for c in f['board']['hand'])
                        row['expiry']=1
                    v['ok']=True
                except Exception:
                    v['error']=traceback.format_exc()[-1080:];print(i,v['error'],flush=True)
                save(file,v)
            v=get(file)
            if not v['ok']:continue
            data.append(v['row'])
    print(len(data),Counter(r['name']for r in data if r['played']),flush=True)
    assert len(data)==len(zs)
    table(label+'.csv',data)
if __name__=='__main__':run(*sys.argv[1:])
