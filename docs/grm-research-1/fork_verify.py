"""Alternate factorization and original complete enumerator. No controller updates."""
from fork_setup import *
from exact_meter import batch
from itertools import product

@lru_cache(None)
def columns():
    spec=[];grp=[]
    for abc in combinations(range(8),3):
        for i in abc:
            j,k=sorted(set(abc)-{i})
            for p,q in product(range(4),repeat=2):
                if p==q and p<2 and i>min(abc):continue
                spec.append((i,j,k,p,q))
                grp.append((sum(1<<x for x in abc),min(2,q)))
    assert len(grp)==2464
    (mask,t)=np.array(grp,np.int32).T
    a,b=np.where((mask[:,None]&mask[None])==0)
    a=a.astype(np.int32);b=b.astype(np.int32)
    links=[]
    for op in [0,1,2]:
        keep=(a<b)&(t[a]!=op)&(t[b]!=op) if op!=2 else np.ones(len(a),bool)
        links.append((op,a[keep],b[keep]))
    assert sum(len(i) for _,i,_ in links)==1731520
    return np.array(spec).T,links

def plus(op,a,b):
    if isinstance(op,int):return a+b if op==0 else a*b if op==1 else np.maximum(0,a-b)
    return np.choose(op[:,None],[a+b,a*b,np.maximum(a-b,0),np.maximum(b-a,0)])
def extra(x,y):
    (i,j,k,p,q),links=columns()
    t=plus(q,x[i],plus(p,x[j],x[k]))
    totals=np.zeros(2,np.int64)
    order=np.concatenate([s+np.argsort(-y[s:e])for s,e in [(0,16),(16,64)]])
    for op,a,b in links:
        for j,v in enumerate(order):
            matches=plus(op,t[:,v][a],t[:,v][b])==y[v]
            a=a[matches];b=b[matches]
            if j in (15,63):totals[int(j>15)]+=len(a)
            if not len(a):break
    return totals
def expression(s,x):
    # Canonicalize +/* by flattening, independently of catalog order.
    stack=[]
    for t in s:
        if t in 'abcdefgh':
            stack.append((x[ord(t)-97],1,t,()))
            continue
        b,m,q,g=stack.pop()
        a,n,p,f=stack.pop()
        sizes=(f if p==t and t!='-'else (n,))+(g if q==t and t!='-'else (m,))
        stack.append((plus('+*-'.index(t),a,b),n+m,t,sizes))
    v,k,_,sizes=stack.pop()
    assert not stack and k==len(set(s).intersection('abcdefgh'))
    return v,k,sizes==(3,3)
def recover():
    assert Path('fork-lock.json').is_file()
    cfg=js('fork-lock.json')
    assert cfg['inputs']==fh(Q/'issued.npz')
    proposals=js(Q/'all.json')
    feed=get_np(Q/'issued.npz')
    logs=[]
    for i,h in proposals['parts'].items():
        file=Q/('chunk-'+i+'.gz')
        assert fh(file)==h
        start=int(i);block=unpack(file);rows=block['proposals']
        out=Q/f'count-{i}.json'
        if out.exists():
            v=js(out);assert v['program']==fh('fork_verify.py')and v['input']==h
        else:
            assert left()>6000 and not Path('PAUSE').exists()
            items=list(zip(feed['x'][start:start+48],feed['y'][start:start+48]))
            r,note=batch(items,6)
            assert note['observations']==block['query']
            tally=[]
            for (x,y),typed,baseline in zip(items,rows,r,strict=True):
                assert typed['additional']==1731520
                values=extra(x,y)if typed['result']['full64'][0]==6 else [0,0]
                for j,d in enumerate([16,64]):
                    full=typed['result']['full%d'%d];part=typed['result']['part%d'%d]
                    k,n,eligible=baseline['stages'][str(d)]
                    assert [k,n,eligible[0]]==full
                    if k==6:assert n-values[j]==part[1]and (part[0]==6)==(n!=values[j])
                    else:assert full==part
                    if part[0]:
                        v,l,split=expression(part[2],x)
                        assert not split and part[0]==l and np.array_equal(v[:d],y[:d])
                tally.append(list(map(int,values)))
            v=dict(program=fh('fork_verify.py'),input=h,alternate=note,split_at_minimum_six=tally)
            put(out,v)
            print(now(),i,round(note['elapsed'],1),flush=True)
        logs.append(dict(start=start,n=len(rows),seconds=block['sec'],cpu_cs=block['cpu_ms']/1000,check_cpu=v['alternate']['cpu'],check_sec=v['alternate']['elapsed'],check_pid=v['alternate']['pid'],additional=rows[0]['additional'],comparisons=sum(a['comparisons']for a in rows),record=fh(out)))
        safety()
    assert sum(v['n']for v in logs)==576
    print(put('fork-counted.json',dict(inputs=fh(Q/'all.json'),cost=table('fork-resources',logs))))
if __name__=='__main__':
    with job('fork-independent'):recover()
