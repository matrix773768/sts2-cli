"""Property checks against native menus and event streams, not strategy evaluation."""
from line5 import *
import traceback
def cases(reps):
    seq=iter(itertools.islice(masters('development'),200,5400))
    for i in ORDER:
        for a in DECK:
            for _ in range(3):yield f'old.{i}.{a}',dict(seed=seed(next(seq),i,a),init=True)
    enc=[IDS[0],IDS[4],IDS[7],IDS[19],'FUZZY_WURM_CRAWLER_WEAK','NIBBITS_WEAK','SEAPUNK_WEAK','SLUDGE_SPINNER_WEAK','SHRINKER_BEETLE_WEAK','TOADPOLES_WEAK','SLIMES_WEAK']
    for k in range(4,25):
        if not KINDS[k]:continue
        for u in (0,1):
            for j in range(reps):
                y=dict(enc=enc[j%len(enc)],add=[[KINDS[k],u]],upgrade=[0,5,9]if j%3==1 else [])
                if j%3==2:y['add'].append(['ShrugItOff',0])
                yield f'{KINDS[k]}.{u}',dict(seed=seed(next(seq),0,0),init=True,control=y)
    for k in [*BATCH1,19929,32329,23297]:
        for j in range(reps):yield f'real.{k}',prefix(k)
def exercise(ver,tag,inputs,script=None):
    p=Probe('g3');m=Machine(ver)
    rng=random.Random(31415)
    allc=Counter();bad=Counter()
    for n,(name,inp)in enumerate(inputs):
        safe()
        root=name.split('.')[0];moves=[];last=None
        def choose(g,s,m,v,k):
            nonlocal last
            def priority(a):
                return (a!=0,root==g.label(a).split(':')[0].strip('+'),a>64 and a<81,rng.random())
            a=rng.choice(v) if rng.random()<0.27 else max(v,key=priority)
            if script:a=script(name,n,g,s,v,k,a,rng)
            last=(a,list(map(str,s)))
            moves.append(g.label(a))
            return a,None
        try:
            row=play(p,m,inp,choose)
            if n%5==0:cold(p,m,inp,row)
            allc.update(moves)
            if n%100==0:print(n,len(bad),now(),flush=True)
        except (AssertionError,ValueError,IndexError,KeyError)as e:
            f=traceback.extract_tb(e.__traceback__)[-1]
            err=f'{f.name}/{f.lineno}'
            bad[name+':'+err]+=1
            row=dict(error=err,line=f.line,detail=str(e)[:1200],moves=moves,history=last)
            if sum(bad.values())<=6:print('unexpected',n,name,err,str(e)[:202],flush=True)
        store(f'diff/{tag}/{n:05}.gz',dict(id=n,group=name,inp=inp,result=row))
    p.close();m.close()
    print('diff',n+1,sum(allc.values()),sum(bad.values()),bad.most_common(8),now(),flush=True)
    store(f'diff/{tag}.json',dict(backend=ver,count=n+1,actions=allc,bad=bad,at=now(),files=source(J/f'diff/{tag}'),code={x:hashfile(HOME/x)for x in ['compare5.py','math5.py','differ5.py']}))
if __name__=='__main__':exercise(sys.argv[1],sys.argv[2],cases(int(sys.argv[3])))
