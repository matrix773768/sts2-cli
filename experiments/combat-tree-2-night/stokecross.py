"""Repeated-print and role coverage. No probe receives an action chosen from an unrevealed name."""
from stokeplay import *
def fixtures(n,start):
    who=disjoint(n,start)
    prior=set(t['seed']for t in get('tritest3/lock.json')['items'])
    assert not set(who)&prior
    return [dict(seed=seed,init=True,control=dict(enc='MAWLER_NORMAL',remove=[0]*10,add=[['Stoke',0]]+[['Anger',0]]*3))for seed in who]
def check(w,u,pr,r,i):
    f,=pr(**r)
    steps=[];row=dict(i=i,n=1+i%4,ticket='',grant='',played='',repeat=0,commands=0)
    out=dict(init=f,row=row,steps=steps,ok=False)
    try:
        g=bind(f);s=g.init
        def issue(a):
            nonlocal f,s
            m=w.compare8(g,s,u,f);idx=m[a]
            step=dict(s=s,a=a,index=idx);steps.append(step)
            nf,=pr(actions=[idx]);step['frame']=nf
            s,fee,b,d=w.edge8(g,s,a,u,s[123],nf)
            assert 0<b<=d
            step.update(paid=fee,num=b,den=d)
            row['commands']+=1
            f=nf
        n=row['n']
        for j in range(4-n):issue(1+4*g.tags.index((14,0)))
        assert len(f['board']['hand'])==n+1
        issue(first(g))
        names=reveal(s)
        assert len(names)==n and any(v['kind']=='Stoke'for v in f['board']['discard'])
        row.update(ticket=index(f['board']['hand']),grant=','.join(names),repeat=int(n!=len(set(names))))
        assert steps[-1]['num']==1 and steps[-1]['den']==78**n
        played=[];w.compare8(g,s,u,f)
        for j in range(n):
            want=names[(j+i//4)%n]
            if not s:break
            m=w.compare8(g,s,u,f);b=f['board']
            for a,idx in m.items():
                text=f['detail'][idx]
                if not text.startswith('PlayCard'):continue
                c=b['hand'][int(re.findall(r'\d+',text)[0])]
                if c['kind']!=want:continue
                issue(a);played.append(want)
                if s and s[27]:
                    issue(min(w.compare8(g,s,u,f)))
                    assert not s or not s[27]
                break
        row['played']=','.join(played)
        if s:
            issue(0)
            if s:
                m=w.compare8(g,s,u,f)
                assert first(g)not in m
        out['ok']=True
    except Exception as e:out.update(error=exc(e),trace=traceback.format_exc()[-1130:])
    return out
def run(dst='stovetest',tag='v59a',n='128',start='39600'):
    w=load();qs=fixtures(int(n),int(start));errors=Counter();stats=Counter()
    keep(dst+'/lock.json',dict(items=qs,tag=tag,code=pin(HOME/'stokecross.py'),
        play='Anger to 1 through 4 other cards by index. Original Stoke once. Cyclically request enabled plays. End, inspect reshuffle.'))
    with closing(gates8.Probe('g3'))as pr,observe(tag)as u:
        for i,r in enumerate(qs):
            name=f'{dst}/{i}.gz'
            if not i%48:guard()
            if (OUT/name).exists():v=get(name)
            else:
                v=check(w,u,pr,r,i)
                save(name,v)
            if not v['ok']:
                k=v['error'].split()[0];errors[k]+=1
                if errors[k]<=2:print(i,v['row'],v['error'])
            else:stats[v['row']['n']]+=1
    print(stats,errors)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
