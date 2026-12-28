"""Native differential on independently designated Orobic Acid prefixes."""
from acidplay import *
def fixtures(n,start):
    seeds=disjoint(n,start)
    for src in ('control55','rush2-test','proof55','relay-end','duet','wash','lottery','cut2'):
        assert set(seeds).isdisjoint(v['seed']for v in get(src+'/lock.json').get('items',[]))
    return [dict(seed=seed,init=True,control=dict(enc='MAWLER_NORMAL',potions=[ACID],add=[
        ['DefendIronclad',0],['BattleTrance',0],['PerfectedStrike',0],['Tremble',0]]))for seed in seeds]
def check(w,u,pr,r,i):
    f,=pr(**r)
    steps=[];row=dict(i=i,ticket='',grant='',played='',a=0,s=0,p=0,commands=0)
    out=dict(init=f,row=row,steps=steps,ok=False)
    try:
        g=admit(f);s=g.init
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
        issue(82)
        chosen=names(s);row['grant']=','.join(chosen)
        row['ticket']=ticket(f['board']['hand'][-3:])
        assert steps[-1]['num']==1 and steps[-1]['den']==16038
        played=[]
        for j in range(3):
            if i%9==8:break
            k=(i+j)%3
            v=chosen[k]
            if not s:break
            m=w.compare8(g,s,u,f);b=f['board']
            for a,idx in m.items():
                text=f['detail'][idx]
                if not text.startswith('PlayCard'):continue
                c=b['hand'][int(re.findall(r'\d+',text)[0])]
                if c['kind']!=v or [0,13]not in c['cost_modifiers']and v!='Whirlwind':continue
                issue(a);row['asp'[k]]=1;played.append(v)
                if s and s[27]:
                    issue(min(w.compare8(g,s,u,f)))
                    assert not s or not s[27]
                break
        row['played']=','.join(played)
        if s:
            issue(0)
            if s:
                assert not(s[41]or s[144]or s[145])
                assert not any([0,13]in v['cost_modifiers'] for v in w.math5.keys(f['board'])+f['board']['top'])
                w.compare8(g,s,u,f)
        out['ok']=True
    except Exception as e:
        out.update(error=exc(e),trace=traceback.format_exc()[-1050:])
    return out
def run(dst='tritest',tag='v56',n='64',start='37200'):
    w=setup56();zs=fixtures(int(n),int(start))
    keep(dst+'/lock.json',dict(items=zs,code=pin(HOME/'acidtest.py'),tag=tag,
           policy='Drink. Cyclic Attack, Skill and Power order by public case index. Every ninth case expires unused. End.'))
    with closing(gates8.Probe('g3'))as pr,observe(tag)as u:
        good=0;issues=Counter();lens=Counter()
        for i,r in enumerate(zs):
            guard();name=f'{dst}/{i}.gz'
            if (OUT/name).exists():v=get(name)
            else:
                v=check(w,u,pr,r,i)
                save(name,v)
            if not v['ok']:
                err=v['error'].split(' ')[0];issues[err]+=1
                if issues[err]<=2:print(i,v['row'],v['error'],flush=True)
            else:good+=1
            lens[v['row']['commands']]+=1
        print(good,lens,issues)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
