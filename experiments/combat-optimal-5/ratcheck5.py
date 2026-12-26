"""Check the restricted two-turn optimum at 21234. Physical deck subsets,
permuted card identities, direct transition for the first turn and a
separate minimization on the last turn. No caller is eligible before T3."""
from ratplan5 import *
def opening(s,t):
    # Ordered physical subsets of the hand. Only Bash, TwinStrike,
    # PerfectedStrike+, Defend and Clumsy are in this root.
    assert s.hand==(1,2,8,9,11)
    assert [(e.life,e.move)for e in s.pack]==[(21,2),(18,0),(20,1)]
    outcomes={}
    def step(cards,hp,v,energy,block,used,seq):
        paid=max(0,9*(hp[1]>0)+7*(hp[2]>0)-block)
        key=(hp,v,energy,block,used,cards)
        outcomes.setdefault(key,(paid,seq))
        for k in cards:
            cost={1:1,2:2,8:2,9:1,11:10}[k]
            if cost>energy:continue
            rest=tuple(j for j in cards if j!=k)
            if k==1:
                step(rest,hp,v,energy-1,block+5,used,seq+[(1,0)])
            else:
                for j,health in enumerate(hp):
                    if health==0:continue
                    damage={2:8,8:24,9:5}[k]*(3 if v[j]else 2)//2*(2 if k==9 else 1)
                    h=list(hp);h[j]=max(0,h[j]-damage)
                    w=list(v);w[j]=(w[j]+2*(k==2))if h[j]else 0
                    step(rest,tuple(h),tuple(w),energy-cost,block,True,seq+[(k,j)])
    step(s.hand,(21,18,20),(0,0,0),3,0,False,[])
    return outcomes
def check(tag):
    s,t=start(real(21234));proof=read(J/f'rat/{tag}/summary.json')
    candidates=opening(s,t)
    assert len(candidates)==len(proof['all'])
    threshold=Fraction(proof['chosen']['total'])
    count=Counter(tuple(s.bag[j]for j in ss)for ss in itertools.combinations(range(len(s.bag)),5))
    size=sum(count.values());assert size==1287
    rows=[]
    for (hp,v,energy,guard,attacked,hand),(paid,seq)in candidates.items():
        if paid>threshold:continue
        score=0;n=0;dist=Counter()
        for pattern in itertools.product(*[opts if hp[j]else [0]for j,opts in enumerate([[0,1],[1,2],[0,2]])]):
            foes=tuple(Rodent(2+j,h,h,pattern[j],vuln=max(0,v[j]-1))for j,h in enumerate(hp))
            for dealt,num in count.items():
                y=Turn(foes,dealt,(),(),energy=5+int(not attacked),frail=int(hp[0]>0),first=False)
                q=independent_loss(y,t);score+=num*q;n+=num;dist[q]+=num
        val=Fraction(score,n)+paid
        rows.append(dict(taps=seq,count=n,expanded=len(count)*(n//size),now=paid,total=str(val),hist={str(k):str(Fraction(c,n))for k,c in dist.items()}))
    select=min(rows,key=lambda x:Fraction(x['total']))
    assert threshold==Fraction(select['total'])
    assert sorted((r['total'],r['hist'])for r in rows)==sorted((q['total'],q['detail']['hist'])for q in proof['all']if 'total'in q)
    store(f'rat/{tag}/independent.json',dict(rows=rows,n=len(candidates),value=str(threshold),at=now()))
    print(len(candidates),len(rows),[(r['expanded'],r['total'])for r in rows],float(threshold),now(),flush=True)
if __name__=='__main__':check(sys.argv[1])
