"""Cost controls, additional small support proofs, denial and trigger checks on development only."""
from real1 import *
from qa1 import FAMILIES
from itertools import combinations
def physical(b,n):
    pool=[1<<(8*k)for k in range(16)for _ in range(b>>(8*k)&255)]
    assert len(pool)>=n
    count=Counter(b-sum(v)for v in combinations(pool,n))
    return {k:F(v,sum(count.values()))for k,v in count.items()}
def all_actions(lab,m,rows):
    reports=[]
    for family,adds in FAMILIES.items():
        special=adds[0]
        if family=='exhaust':special='BurningPact'
        for r in rows:
            if r['family']!=family or r['inp']['control']['enc']!=IDS[0]:continue
            f,=lab(**r['inp']);g=Game(f)
            actions=check.compare(g,g.init,m,f)
            if not any(g.label(a).startswith(special)for a in actions):continue
            counts=[];s=g.init
            for a,idx in actions.items():
                price,n,turn,den,opts=m.step(g,s,a)
                assert turn==(a==0)
                active=g.label(a).rstrip('+')
                if active.startswith(('Bloodletting','Impervious','BurningPact','TwinStrike','Headbutt')):assert n==0
                if active.startswith('ShrugItOff'):assert n==1
                if active.startswith('PommelStrike'):assert n==1+g.data[(a-1)//4][1]
                if turn:assert n==5
                support=Counter()
                for w,y in opts:
                    support[y[1]]+=F(w,den)
                    if n:
                        start=0 if turn else s[0]-(1<<(((a-1)//4)*8))
                        assert y[0]==start+(s[1]-y[1])
                assert support==physical(s[1],n)
                nf=lab(**r['inp'],actions=[idx])[-1]
                y,bill,w,d=check.audit_edge(g,s,a,m,f['board']['hp'],nf)
                assert price==bill and w<=d
                counts.append([a,idx,active,n,den,len(opts),sha(raw(nf))])
            reports.append(dict(group=family,s=r['s'],actions=counts));break
        else:raise ValueError(family)
    return reports
def trigger(lab,m,rows):
    stats=Counter();proof={}
    for r in rows:
        if r['family']not in ('exhaust','hits'):continue
        st=r['course']['states']
        for x in st:
            s=tuple(map(int,x['state']));a=x['action']
            if r['family']=='exhaust'and s[27]==16 and s[146]and 'choose'not in proof:
                f,=lab(**r['inp']);g=Game(f)
                assert 0 not in m.menu(g,s) and 81 not in m.menu(g,s)
                v=list(s);v[146]=0
                q=m.step(g,s,a);silent=m.step(g,v,a)
                assert q[:4]==silent[:4]and len(q[4])==len(silent[4])
                for (w,y),(b,z)in zip(q[4],silent[4],strict=True):
                    assert w==b and y[22]-z[22]==s[146]and y[27]==y[30]==0
                    assert y[0]==s[0]-(1<<(8*(a-65)))+(s[1]-y[1])if not s[2]and s[1]!=0 else True
                proof['choose']=[r['s'],s[146],a,q[1],q[3],len(q[4])]
            if r['family']=='hits'and x['label'].startswith('TwinStrike'):
                j=(a-1)%4
                if s[3+j]<=0 or s[6+j]>0 or s[20]or s[18]:continue
                f,=lab(**r['inp']);g=Game(f)
                base=g.data[(a-1)//4][3]
                per=base*3//2 if s[9+j]else base
                cost,draw,turn,den,[(w,y)]=m.step(g,s,a)
                assert y[3+j]==max(0,s[3+j]-per*2)
                stats['eligible']+=1
                if s[9+j]and base%2:stats['round_each']+=1
                if s[3+j]<=per:stats['first_kill']+=1
                if 'first'not in proof:
                    v=list(s);v[3+j]=1;v[9+j]=1
                    _,n,_,_,[(_,z)]=m.step(g,v,a)
                    assert z[3+j]==0 and n==0 and z[4-j]==v[4-j]
                    proof['first']=[r['s'],j,base]
    assert 'choose'in proof and 'first'in proof
    return dict(hits=stats,proof=proof)
def qa():
    rows=read(M/'qa/full.gz')['rows']
    lab=Probe('g3');m=Wide('w4')
    try:extra=dict(support=all_actions(lab,m,rows),edges=trigger(lab,m,rows))
    finally:lab.close();m.close()
    detail=[]
    for f in FAMILIES:
        part=[r for r in rows if r['family']==f]
        v=sum((Counter(r['counts'])for r in part),Counter())
        detail.append(dict(group=f,n=len(part),success=sum('course'in r for r in part),planner=sum('planned'in r for r in part),
            states=sum(len(r['course']['states'])for r in part),fan=sum(len(r['fan'])for r in part),
            successor=sum(z[8] for r in part for z in r['fan']),choice=v['choice'],top=v['visible_top'],reshuffle=v['immediate_shuffle'],
            lethal=v['terminal_card'],errors=sum('error'in r for r in part)))
    extra['development']=detail
    rows=read(M/'qa/after.gz')['rows']
    for g in (0,1):
        group=[x for x in rows if x['group']==g]
        assert all(x['screen']['admit']for x in group)
        extra['cross'+str(g)]=dict(n=len(group),complete=sum('actual'in x for x in group),deaths=sum(x['actual']['row']['dead'] for x in group),
            steps=sum(len(x['actual']['row']['states'])for x in group),errors=sum('error'in x for x in group),fan=sum(len(x['test']['fan'])for x in group),
            labels=Counter(y['label'].split(':')[0]for x in group for y in x['actual']['row']['states']))
    r=results('dev0','build','dev')
    spells=[[x for x in z['ok']['new']['row']['states']if x['label'].startswith('Bash')]for z in r]
    assert all([int(x['state'][-1])for x in xs]==[int(j==0)for j in range(len(xs))] for xs in spells)
    extra.update(sown=dict(n=len(spells),seen=sum(bool(x)for x in spells),casts=sum(map(len,spells)),repeat=sum(len(x)>1 for x in spells)))
    csv1(MD/'FAN.csv',detail)
    return extra
def micro():
    data=read(M/'qa/compact.json')['reports']
    out=[];table=[]
    for r in data:
        if r['j']==0:
            calls=[v/n for v,n in zip(r['ns'],[50000,50000,10000,1000,500,50000,50000],strict=True)]
            out.append(dict(i=r['i'],a=r['a'],**dict(zip('copy end specialize emit deal hot_menu hit'.split(),calls))))
            v=[u for u in data if (u['i'],u['a'])==(r['i'],r['a'])]
            table.append(dict(i=r['i'],a=r['a'],states=len(v),legal=sum(z['legal']for z in v),
                **{name:sum(z['ops'][j]for z in v)for j,name in enumerate('S D B C H IronWave P R F V end'.split())}))
    csv1(MD/'HOT.csv',out);csv1(MD/'PATH.csv',table)
    return {k:statistics.median(x[k]for x in out)for k in list(out[0])[2:]}
def costs():
    rows=read(M/'stress/16.gz');out=[]
    for i in range(16):
        group=rows[4*i:4*i+4]
        assert len({(r['s'],r['i'],tuple(r['hp']))for r in group})==1
    for j,cell in enumerate(['D0','R','Bloodletting','R+Bloodletting']):
        data=[x['runs']for x in rows if x['cell']==j]
        for x in data:
            for k in ('act','lo','up','edges','nodes','memo'):
                assert len({r[k]for r in x.values()})==1
        measures={k:sum(x['ws'][k]for x in data)for k in ('nodes','edges','memo','leaves','proof','total','lookups')}
        ops=measures.pop('proof');shuffles=measures.pop('total')
        costs={name+'_'+k:sum(x[name][k]for x in data)for name in ('w4','w8')for k in ('cpu','solve_ns','wall')}
        out.append(dict(cell=cell,n=len(data),distinct=ops,reshuffle=shuffles,**measures,**costs,
           w8_per_node_ns=costs['w8_solve_ns']/measures['nodes']))
    csv1(MD/'FACTORIAL.csv',out)
    return out
if __name__=='__main__':
    v=qa();v['micro_ns']=micro();v['factor']=costs()
    print(v['micro_ns'],v['edges'],v['sown'],v['cross0'],v['cross1'])
    print([(r['group'],len(r['actions']),sum(a[5]for a in r['actions']))for r in v['support']])
    put1('profile.json',v)
