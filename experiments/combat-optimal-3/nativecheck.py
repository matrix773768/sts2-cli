from delta import *
from prove3 import OUT,file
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
        if not targets or 'board'not in f:break
        new=bool(targets[0][0]);e=targets[0][4];d=targets[0][5]
        if new:t=max(0,t-1);ns=[y[1]for y in targets]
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
        assert rid(g)==k and (c['death']or c['win']==1 and cost==sum(x[1]for x in parts))
        assert lab(seed=n,init=True,actions=tape)==v
        out.append(dict(seed=n,root=k,init=sha(raw(v[0])),digest=sha(raw(v)),c=c,tape=tape,loss=cost,parts=parts))
    assert len(out)==len(roots(i))
    return out
def random_run(lab,s,k):
    f=lab.start(s);v=[f];tape=[];rng=random.Random(1216+s)
    while 'board'in f:
        m=f['menu']
        n=next((j for j,u in enumerate(m)if u[0]in 'HIPRFV'and k%2),rng.randrange(len(m)))
        tape.append(n);f,=lab(actions=[n]);v.append(f)
    c=Counter()
    try:g,cost,hist=replay(s,v,c)
    except Exception:put(OUT/f'incident/{s}.gz',v);raise
    assert v==lab(seed=s,init=True,actions=tape)
    return dict(seed=s,c=c,root=rid(g),digest=sha(raw(v)),loss=cost,tape=tape)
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
    if file(0,29).exists()and not (OUT/'randomT.gz').exists():
        put(OUT/'randomT.gz',[random_run(lab,seed(s,i,a),j)for j,(s,i,k,_)in enumerate(design['random'])if i==0 for a in (29,30,31)])
    for i,a in cases(True):
        q=OUT/f'witness/{cell(i,a)}.gz'
        if q.exists()or not file(i,a).exists():continue
        out=validate(lab,i,a,design['witness'])
        put(q,out);gc.collect()
        print(cell(i,a),len(out),sum(x['c']['death']for x in out),now(),flush=True)
    lab.close()
if __name__=='__main__':main()
