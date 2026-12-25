from fight4 import *
def validate_cases(items,key):
    path=K/f'check/{key}.gz'
    if path.exists():return
    lab=Lab();plays=[];ctr=Counter()
    for i,a in items:
        for s,j,k,h in read(K/'design.json')['random']:
            if i!=j:continue
            n=seed(s,i,a);v=lab.start(n);rng=random.Random(n);trace=[v];tape=[]
            while 'board'in v:
                j=rng.randrange(len(v['menu']));tape.append(j)
                v,=lab(actions=[j]);trace.append(v)
            c=Counter()
            try:g,l,history=replay(n,trace,c)
            except Exception:put(K/f'incident/holdout-{n}.gz',trace);raise
            assert rid(g)==k and c['win']+c['death']==1
            ctr.update(c);plays.append(dict(i=i,a=a,n=n,k=k,loss=l,digest=sha(raw(trace)),tape=tape,c=c))
    lab.close();lab=Lab()
    for q in reversed(plays):
        v=lab(seed=q['n'],init=True,actions=q['tape'])
        assert q['digest']==sha(raw(v))
    lab.close()
    put(path,dict(rows=plays,total=ctr))
    print(key,len(plays),ctr,now(),flush=True)
if __name__=='__main__':
    if len(sys.argv)==1:validate_cases(cases(),'holdout')
    else:validate_cases([(0,29),(0,30)],'challenge')
