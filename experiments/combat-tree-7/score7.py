"""Paired master-cluster summaries. All comparisons use an identical key intersection."""
from cold7 import *
from statistics import median
def times(xs):
    a=sorted(xs);n=len(xs)
    return dict(ms=mean(a),median=median(a),p95=a[math.ceil(n*.95)-1],p99=a[math.ceil(n*.99)-1],maximum=max(a))
def interval(values):
    n=len(values);avg=mean(values);rng=random.Random(62025)
    draws=sorted(sum(rng.choices(values,k=n))/n for j in range(10000))if any(values)else [0]*10000
    omit=max(range(n),key=lambda i:abs(values[i]))
    return dict(mean=avg,low=draws[249],high=draws[9749],best=max(values),worst=min(values),omit=omit,
       drop=mean([x for j,x in enumerate(values)if j!=omit]),plus=sum(x>0 for x in values),minus=sum(x<0 for x in values))
def contrasts():
    names={a:([(a,a.split('-')[0]+'-B')])for a in ORDERS[0]if not a.endswith('-B')}
    for a in ['E','J51','J173']:names[a+'-inc']=[(a+'-D',a+'-P')]
    for y in ('D','P','Q','inc'):
        names['S-'+y]=[(k+'-'+('D'if y=='inc'else y),k+'-'+('P'if y=='inc'else 'B'))for k in ('J51','J173')]
    for a in ('L-G','L-B','K-B','K-Q','E-H'):names[a+'_E58']=[(a,'E-B')]
    names['D_cost']=[('E-D','E-C')]
    names['L-G_cost']=[('L-G','L-A')]
    names['L-G_guard']=[('L-G','L-R')]
    names['L-G_free']=[('L-G','L-U')]
    names['E-A_cost']=[('E-A','E-U')]
    for u in ['E-Gcost','E-Gfree','E-R']:names['E-G_vs_'+u]=[('E-G',u)]
    return names
def flatten(v):
    t=v['T'];m=v.get('M7',[]);j=v.get('J7',[]);j6=v.get('J',[])
    source0=source(v);a=take(v)
    l,h,w=certinfo(v)
    return dict(cost=v['B'][0][0],dose=v['B'][0][-1],discard=sum(x in DROP for x in flat(v)),won=v['B'][0][1],
        ms=v['wall']/1e6,cpu=v['cpu']/1e6,rust=v['ns']/1e6,step=len(t),atomic=len(flat(v)),tape=tuple(flat(v)),
        source=source0,applied=int(a!=None),strict=int(source0 in (1,5,6)),promise=F(l-h,Q)if triggered(v)else F(),
        legacy=len(j6),legacy_nodes=sum(x[12]for x in j6),legacy_ms=sum(x[-1]for x in j6)/1e6,legacy_ok=sum(x[4]==1 for x in j6),
        requests=len(j),nodes=sum(x[2]for x in m),edges=sum(x[3]for x in m),rows=sum(x[4]for x in m),
        refused=sum(x[2]==0 for x in j),finite=sum(x[16]<INF for x in j),closed=sum(x[16]==x[15] for x in j),peeks=sum(x[23]for x in j),
        peek_ms=sum(x[18]for x in m)/1e6,new_ms=sum(x[-1]for x in m)/1e6,denied_ms=sum(x[-1]for x,y in zip(m,j,strict=True)if not y[2])/1e6,
        scripts=sum(r[6]for r in v.get('Z7',[])),novel=sum(r[8]for r in v.get('Z7',[])),rejected=sum(r[9]for r in v.get('Z7',[])),
        script_ms=sum(r[13]for r in v.get('Z7',[]))/1e6,leaves=sum(r[7]for r in v.get('C7',[])),leaf_ms=sum(r[10]for r in v.get('C7',[]))/1e6)
def rows(z,n):
    pop=past('pool.gz');out=[]
    for pos in range(n):
        q,r,key=sample(z,pop,pos)
        out.append({name:flatten(v)for name,v in q['games'].items()})
    return out
def totals(data,z,n):
    work=[];timing=[];slow=[];ledger=[]
    for name in ORDERS[0]:
        group0=[(i,s[name])for i,s in enumerate(data)if name in s];u=[x for _,x in group0]
        assert len(u)==(n if name in EXT else 512)
        first=max(group0,key=lambda p:p[1]['ms'])
        wall=times([t['ms']for t in u])
        row=dict(name=name,n=len(u),won=sum(t['won']for t in u),paid=mean(t['cost']for t in u),doses=sum(t['dose']for t in u),
            discard=sum(t['discard']for t in u),cpu=mean(t['cpu']for t in u),rust=mean(t['rust']for t in u),
            **wall,longest=first[0],rel=sum(t['ms']for t in u)/sum(data[ix][name.split('-')[0]+'-B']['ms']for ix,t in group0))
        timing.append(row);slow.append([first[0],name])
        w={s:sum(t[s]for t in u)for s in u[0]if s not in ('cost','dose','discard','won','ms','cpu','rust','tape','source','promise')}
        work.append(dict(name=name,n=len(u),**w,direct=sum(t['source']==1 for t in u),frozen=sum(t['source']==5 for t in u),
            early=sum(t['source']==3 for t in u),margin=str(sum(t['promise']for t in u))))
        ledger.extend([[i,name,t['cost'],t['dose'],t['source'],t['ms'],t['cpu'],str(t['promise'])]for i,t in group0])
    table('TIMING.csv',timing);table('WORK.csv',work);save('summary/slow.json',slow);save('summary/ledger.gz',ledger)
def compare(z,data,name,pairs,group,indices):
    allowed=list(sorted(indices))
    stats=[];by={i:[]for i in allowed}
    changed=plus=minus=k=0
    for ix,d in enumerate(data):
        i=ix%128
        if i not in by or any(a not in d or b not in d for a,b in pairs):continue
        if group=='first'and ix>=512 or group=='later'and ix<512:continue
        cost=0;k+=1
        for a,b in pairs:
            u,v=d[a],d[b];s=v['cost']-u['cost']
            stats.append((v['cost'],u['cost'],v['ms'],u['ms'],u['dose']-v['dose']))
            changed+=int(u['tape']!=v['tape']);plus+=s>0;minus+=s<0;cost+=s
        by[i].append(cost/len(pairs))
    assert len({len(seq)for seq in by.values()})==1 and k
    vals=[mean(g)for g in by.values()]
    results=interval(vals)
    results['omit']=allowed[results['omit']]
    return dict(name=name,group=group,pairs=len(stats),masters=len(by),per=len(by[allowed[0]]),
       old=mean(y[0]for y in stats),new=mean(y[1]for y in stats),changed=changed,gain=plus,harm=minus,dose_delta=sum(y[4]for y in stats),
       old_ms=mean(y[2]for y in stats),new_ms=mean(y[3]for y in stats),**results)
def main():
    z=lock();n=completed();data=rows(z,n);totals(data,z,n)
    total=[];sets={'all':list(range(128)),'unseen6':sorted(set(range(128))-set(z['start']['observed6'])),'new5':z['fresh5'],'first':list(range(128))}
    if n>512:sets['later']=sets['first']
    for name,pairs in contrasts().items():
        for kind,selection in sets.items():
            if kind!='all'and name not in ('E-D','E-P','E-inc','E-Q','S-D','S-P','S-inc','E-H','E-R','L-G','D_cost'):continue
            if kind=='first'and n==512:continue
            row=compare(z,data,name,pairs,kind,selection)
            total.append(row)
            if kind=='all':print(name,row['pairs'],row['changed'],round(row['mean'],5),round(row['low'],5),round(row['high'],5),round(row['new_ms']))
    table('PAIR.csv',total)
def slow():
    z=lock();roster=past('pool.gz');out=[]
    with serve(TAG)as p:
        for ix,name in get('summary/slow.json'):
            q,r,key=sample(z,roster,ix);v=q['games'][name];opt,b,m=z['program'][name]
            dest=OUT/f'repeat/{ix}-{name}.gz'
            if dest.exists():vs=get(dest)
            else:
                vs=[start(opt,p,r,key,b,m)for _ in range(2)]
                save(dest,vs)
            for u in vs:
                assert old.tape(u)==old.tape(v)and u['B']==v['B'] and u.get('J7')==v.get('J7')and u.get('K7')==v.get('K7')
            out.append(dict(arm=name,pos=ix,enc=r['enc'],original_ms=v['wall']/1e6,second_ms=vs[0]['wall']/1e6,third_ms=vs[1]['wall']/1e6))
    table('SLOW.csv',out)
if __name__=='__main__':
    for arg in sys.argv[1:]:globals()[arg]()
