"""Measured one-turn solver with real calls and no source supplied by oracle."""
from barrierss import *
from statistics import mean
from witnessss import board
def timing():
    v=local()
    v['math12.rs']=once(v['math12.rs'],'let rows=group.into_iter().map(|(l,h,p,r,y)|{',
        '''let rows=crate::wide12::order_ss(&group,small as usize,w.inspect);
        arms.push(json!({"j":i,"path":&f.seq,"rows":rows}));
        continue;
        let rows=group.into_iter().map(|(l,h,p,r,y)|{''')
    v['wide12.rs']+='\n'+(HOME/'orderprobe.rs').read_text('utf8')
    return v
def collect_order(tag,src,label,reps,limit,inspect):
    check();tally=Counter()
    paths=sorted((OUT/'barrier'/src).glob('*.gz'))
    if int(limit):paths=paths[:int(limit)]
    assert paths
    with conf(6415,SS1_GRID=32,SS1_SMALL=int(reps)),closing(Client(tag))as host:
        for k,f in enumerate(paths):
            guard()
            path=f'order/{label}/{f.name}'
            if (OUT/path).exists():continue
            ref=read(f);r=ref['r']
            assert ref['limit']==3
            x=host.wide(query(r),once=True,step_d=r['idx'],inspect=bool(int(inspect)))
            a=x['s']['arms']
            for old,b in zip(ref['arms'],a,strict=True):
                assert old['path']==b['path'] and old['j']==b['j']
                assert len(b['rows'])==18*int(reps)
                known={}
                for rep,n,m,ns,visited,plans,c in b['rows']:
                    assert known.setdefault((n,m),(visited,plans))==(visited,plans)
                    assert 0<=min(visited)<=max(visited)<=n and len(visited)==len(plans)==len(old['rows'])
                    assert c==sum(visited)*int(inspect)
                    tally.update(calls=sum(visited),checked=c)
                tally['laws']+=1
            save(path,orjson.dumps(dict(src=src,hash=digest(f),arms=a,tag=tag,reps=int(reps),ns=x['ns'])))
            if k in (1,4)or k%50==49:info(label,k+1,tally)
    info('finished',tally)
def price_order(label,emit=True):
    from collections import defaultdict
    summary=[];errors=0;examples=[]
    for f in sorted((OUT/'order'/label).glob('*.gz')):
        data=read(f)
        parent=OUT/'barrier'/data['src']/f.name
        assert data['hash']==digest(parent)
        y=read(parent);r=y['r']
        for a,z in zip(data['arms'],y['arms'],strict=True):
            rate=defaultdict(list);by={}
            for rep,n,mode,cost,vis,plans,count in a['rows']:
                assert by.setdefault((n,mode),(vis,plans))==(vis,plans)
                rate[n,mode].append(cost)
            pay=[e[2]if not e[-1]['terminal']else 0. for e in z['rows']]
            wins=[{q[1]for q in board(e[-1])[2]}for e in z['rows']]
            truth=sum(w for w,t in zip(pay,wins)if t)
            for (n,m),(vis,plans)in sorted(by.items()):
                assert len(rate[n,m])==data['reps']
                mass=good=bad=0.
                for i,(p,t,w)in enumerate(zip(plans,wins,pay,strict=True)):
                    if p:
                        assert tuple(p)in t
                        mass+=w
                    own=by[n,0][1][i]
                    good+=w*(bool(p)and not own)
                    bad+=w*(bool(own)and not p)
                    if m and n in(4,8)and bool(p)!=bool(own)and len(examples)<200:
                        examples.append(dict(id=r['key'],j=a['j'],n=n,method=m,target=i,p=w,old=own,new=p))
                summary.append(dict(key=r['key'],donor=r['donor'],cell=r['cell'],j=a['j'],cap=n,mode=m,
                    truth=truth,target=sum(pay),found=mass,improve=good,loss=bad,net=good-bad,
                    cells=len(wins),edges=sum(vis),cost=mean(rate[n,m])))
    if emit:save(f'score/{label}-order.gz',orjson.dumps(dict(rows=summary,examples=examples)))
    for n,m in sorted(by):
        z=[v for v in summary if v['cap']==n and v['mode']==m]
        print(n,m,len(z),*[round(sum(x[k]for x in z),3)for k in ['truth','found','improve','loss','edges']],round(sum(v['cost']for v in z)/1e6,1))
    return summary
if __name__=='__main__':
    task,*a=sys.argv[1:]
    if task=='make':build(a[0],timing())
    elif task=='run':collect_order(*a)
    elif task=='score':price_order(*a)
    else:raise ValueError(task)
