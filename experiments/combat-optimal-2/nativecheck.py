from delta import *
from prove2 import OUT,file
import gc
def execute(lab,i,a,s,solve,t):
    f=lab.start(s);ns=[origin(i,a,f)];frames=[f];tape=[];parts=[];bag=deck(a)
    e=3;d=0;new=True
    while 'board'in f:
        if new:g,h,bag=see(a,f,ns,bag)
        seq,c,l=solve(t,g,bag,h,e,d)
        paid,targets,n,j=boundary(a,g,h,bag,e,d,seq);assert paid==c and len(seq)==j
        for k in seq:
            m=f['menu'].index(k);tape.append(m);f,=lab(actions=[m]);frames.append(f)
        parts.append([seq,c,l])
        if not targets:break
        new=bool(targets[0][0]);e=targets[0][4];d=targets[0][5]
        if new:t-=1;ns=[y[1]for y in targets]
        else:
            v=f['board'];h=counts(v['hand']);bag=counts(v['bag'],True)
            [g]=[x[1]for x in targets if (x[2],x[3])==(bag,h)]
    return frames,tape,parts
def validate(lab,i,a,items):
    obj=read(file(i,a));table={(t,tuple(g),tuple(r),tuple(h),e,d):(seq,c,l)for t,g,r,h,e,d,seq,c,l in obj['graph']}
    out=[]
    for s,ix,k,_ in items:
        if i!=ix:continue
        n=seed(s,i,a)
        v,tape,parts=execute(lab,i,a,n,lambda *args:table[args],obj['t'])
        c=Counter();g,cost,hist=replay(n,v,c)
        assert rid(g)==k and c['win']==1 and cost==sum(x[1]for x in parts)
        assert lab(seed=n,init=True,actions=tape)==v
        out.append(dict(seed=n,root=k,init=sha(raw(v[0])),digest=sha(raw(v)),c=c,tape=tape,loss=cost,parts=parts))
    assert len(out)==len(roots(i))
    return out
def random_run(lab,s,k):
    f=lab.start(s);v=[f];tape=[];rng=random.Random(1216+s)
    while 'board'in f:
        m=f['menu']
        n=next((j for j,u in enumerate(m)if u.startswith('A')and k%2),rng.randrange(len(m)))
        tape.append(n);f,=lab(actions=[n]);v.append(f)
    c=Counter()
    try:g,cost,hist=replay(s,v,c)
    except Exception:put(OUT/f'incident/{s}.gz',v);raise
    assert v==lab(seed=s,init=True,actions=tape)
    return dict(seed=s,c=c,root=rid(g),digest=sha(raw(v)),loss=cost,tape=tape)
def targeted(lab,a):
    # Search only in a separate deterministic rule test. Vary the turn that played the draw card.
    for j in range(1000):
        s=seed(20000+j,0,a)
        f=lab.start(s);v=[f];tape=[];old=False
        for turn in range(12):
            if 'board'not in f:break
            b=f['board'];m=f['menu']
            k=next((x for x in m if x.startswith('A')),None)
            if k and not b['bag'] and 'D'in m:
                for x in ['D',k]:
                    idx=f['menu'].index(x);tape.append(idx);f,=lab(actions=[idx]);v.append(f)
                c=Counter();replay(s,v,c);assert c['recycle_after_play']>0
                return dict(seed=s,tape=tape,counts=c,digest=put(OUT/f'target/{a}.gz',v))
            if k and (j>>turn)%2:
                idx=f['menu'].index(k);tape.append(idx);f,=lab(actions=[idx]);v.append(f)
            while 'board'in f and 'D'in f['menu']:
                idx=f['menu'].index('D');tape.append(idx);f,=lab(actions=[idx]);v.append(f)
            idx=f['menu'].index('E');tape.append(idx);f,=lab(actions=[idx]);v.append(f)
    return None
def main():
    lab=Lab();design=read(K/'design.json')
    if not (OUT/'random.gz').exists():
        results=[]
        for j,(s,i,k,_)in enumerate(design['random']):
            for b,a in cases():
                if b==i:
                    row=random_run(lab,seed(s,i,a),j)
                    assert row['root']==k;results.append(row)
        put(OUT/'random.gz',results);print('random',len(results),sum((Counter(x['c'])for x in results),Counter()),flush=True)
    for i,a in cases():
        q=OUT/f'witness/{cell(i,a)}.gz'
        if q.exists()or not file(i,a).exists():continue
        put(q,validate(lab,i,a,design['witness']));gc.collect()
    print('witness',len(list((OUT/'witness').glob('*.gz'))),flush=True)
    if not (OUT/'target/summary.json').exists():
        r=[targeted(lab,a)for a in (9,10)];put(OUT/'target/summary.json',r);print(r,flush=True)
    lab.close()
if __name__=='__main__':main()
