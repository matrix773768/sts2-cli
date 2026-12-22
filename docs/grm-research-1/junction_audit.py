"""Read-only second implementation for the junction results. Does not import any learner or scorer."""
from lab import *
J=D/'junction'
def source(section):
    root=D/'turn/junction'/section
    cmds=unpack(root/'commands.gz')
    data=[]
    for i in range(0,len(cmds),48):
        f=root/f'raw{i}-0.gz';g=root/f'raw{i}-1.gz'
        assert fh(f)==fh(g)
        if section=='hold':assert min(f.stat().st_mtime_ns,g.stat().st_mtime_ns)>=Path('junction-lock.json').stat().st_mtime_ns
        for seq in unpack(f):
            c=cmds[len(data)]
            assert seq[0][:10]==[0,c[2],c[3],c[4],c[5],c[6],*c[7:11]]
            z={}
            for r in seq:
                k=str(r[0])if r[0]else''
                assert k not in z
                z[k]=[r[3],r[4],r[5],r[2],*r[6:10],r[1]]
            for r in seq:
                k=str(r[0])if r[0]else''
                assert {j for j in z if j and j[:-1]==k}=={k+str(i+1)for i in range(4)if r[18]&(1<<i)}
            data.append(z)
    assert len(cmds)==len(data)
    return cmds,data
def fit_check():
    cmds,data=source('support')
    tasks=unpack(J/'support.gz')
    assert cmds==[q['command']for q in tasks]
    endpoints=[]
    for t,v in zip(tasks,data):
        path='1234'[:len(t['names'])]
        while path not in v:path=path[:-1]
        assert len(path)==len(t['names'])or v[path][1]==0
        endpoints.append(v[path])
    assert endpoints==unpack(J/'truth.gz')
    pred=get_np(J/'support-pred.npz')['before']
    err=np.abs(pred-np.array(endpoints)[:,None]).sum(2)
    prior=js(J/'fits.json')['rows']
    for seed,r in prior.items():
        z=int(seed);ids=[];pool=list(range(len(tasks)))
        def priority(j):
            c=Counter(tuple(k)for k in pred[j,live])
            return sum(n*n for n in c.values())
        order=np.random.default_rng(z).permutation(len(tasks))
        for t in range(17):
            e=err[ids]
            a=(e>0).sum(0);b=e.sum(0)
            best=min(zip(a,b));live=[i for i,p in enumerate(zip(a,b))if p==best]
            assert live==r['eligible'][str(t)]
            if t==16:break
            k=int(order[t])if z else min(pool,key=priority)
            assert r['trace'][t][0]==k
            pool.remove(k);ids.append(k)
    return prior
def evaluate(menu,h,p):
    def value(r):
        own=70-r[8]
        paid=max(0,p-r[3])if r[1]else 0
        return h-r[1]-2*(own+paid)
    def single(u):
        k=max(value(x)for x in u.values())
        return min([s for s in u if value(u[s])==k],key=lambda v:(len(v),v)),k
    items=[single(z)for z in menu]
    best=max(v for k,v in items)
    pick=next(j for j,d in enumerate(items)if d[1]==best)
    return pick,[s for s,v in items],[v for s,v in items],value
def validate():
    ss=js('junction-support.json');h=js('junction-lock.json')
    assert ss['cases']==fh(J/'support.gz')and ss['pred']==fh(J/'support-pred.npz')
    assert h['parent']==fh('junction-support.json')and all(fh(p)==v for p,v in h['file'].items())
    assert all(fh(J/p)==v for p,v in h['inputs'].items())and h['public']==fh(J/'public.gz')
    prior=fit_check()
    cmds,data=source('hold')
    assert data==unpack(J/'reference.gz')
    task=unpack(J/'public.gz')
    assert cmds==[c for u in task for c in u['commands']]and len({u['seed']for u in task})==len(task)
    score=get_np(J/'scored.npz')['scores']
    misses=[];count=0;rows=0;hits=0;reps=[]
    for i,t in enumerate(task):
        f=J/'prediction'/('%04d.gz'%i)
        assert fh(f)==h['parts'][i]
        u=unpack(f);n=t['x'][1]
        ref=data[3*i:3*i+3];spec=[]
        ctl=[evaluate(ref,n,p)for p in t['ps']]
        for menus,decision in u['unique']:
            rows+=1
            value=True;correct=True;actual=[];loss=0;valid=True;picks=[]
            for j,p in enumerate(t['ps']):
                m,paths,levels,_=evaluate(menus,n,p)
                assert [m,paths,levels]==decision[j]
                arm,truth,goal,ev=ctl[j]
                plan=paths[m];picks.append((m,plan))
                value &= levels==goal
                correct &= goal[m]==max(goal)
                branch=ref[m];end=max([k for k in branch if plan.startswith(k)],key=len)
                ok=(end==plan or branch[end][1]==0)
                valid &=ok
                v=max(goal)-ev(branch[end]);loss+=v
                actual.append(ok and not v)
            spec.append([menus==ref,value,correct,*actual,all(actual),loss,valid,picks[0][0]==picks[1][0],ctl[0][0]!=ctl[1][0],picks[0]!=picks[1]])
        assert np.array_equal(score[i],np.asarray(spec)[u['ids']])
        count+=sum(sum(map(len,u['unique'][j][0]))for j in u['ids'])
        q=u['unique'][u['ids'][37]]
        if not score[i,37,5]:
            for j,(m,plans,r)in enumerate(q[1]):
                opt,paths,goal,ev=ctl[j]
                misses.append(dict(root=i,pressure=t['ps'][j],selection=m,plan=plans[m],expected=r[m],real=ev(ref[m][plans[m]]),best=opt,recommend=paths[opt],optimum=max(goal)))
        if score[i,37,5]and not score[i,0,5]:hits+=1
    assert (count,rows)==(h['logical'],h['different'])
    table('junction-errors',misses)
    for r in readtab('junction-draws'):
        z=prior[r['seed']]['eligible'][r['dose']]
        if r['ties']=='first':z=z[:1]
        assert abs(sum(int(score[:,j,5].sum())for j in z)/len(z)-float(r['both']))<1.e-8
    line=next(r for r in readtab('junction-paired')if r['tie']=='mean'and r['dose']=='4'and r['stat']=='both')
    exp={}
    for p,w in prior.items():
        ids=w['eligible']['4']
        exp[p]=sum(int(score[:,j,5].sum())for j in ids)/(len(ids)*len(task))
    active=exp.pop('0')
    v=active-sum(exp.values())/len(exp)
    assert abs(v-float(line['delta']))<1.e-10
    result=dict(sha=fh('junction-lock.json'),audit=fh('junction_audit.py'),gain=hits,primary=v,arms=score.shape[1],unique=rows,plans=score.shape[0]*score.shape[1]*2,nodes=sum(map(len,data)),logical=count,matched=fh(J/'scored.npz'))
    print(put('junction-verified.json',result),result)
if __name__=='__main__':
    with job('junction-audit'):validate()
