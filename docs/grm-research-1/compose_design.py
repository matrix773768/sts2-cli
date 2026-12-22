"""New development questions built without accessing any privileged exam split."""
from tournament import setup,HOME,OPTIONS,STEPS
from lab import *
OUT=D/'compose'
QIDS=[31,32,33]
def structure():
    from itertools import permutations
    r=np.random.default_rng(981774)
    c,p,x,y=setup()
    allocation=r.permutation(720).reshape(-1,3).tolist()
    mapping=js(D/'weak/evidence-map.json')['control']
    frames=[];history=[];repeat=set()
    for g,group in enumerate(allocation):
        forbidden=set(v.tobytes()for i in group for v in x[i].T)
        samples=[]
        for n in range(18):
            rows=[]
            # Each entity uses u0..u7. Other fields are genuine distractors or resources.
            for _ in range(3+n%4):
                while True:
                    a=r.integers(0,8 if n<9 else 11,8,np.int32)
                    if a.tobytes()not in forbidden:break
                forbidden.add(a.tobytes())
                rows.append([*a.tolist(),*r.integers(0,8,8).tolist(),int(r.integers(1,5)),int(r.integers(0,8))])
            w=[int(r.integers(1,8)),int(r.integers(2,8)),int(r.integers(1,25)),n%2,rows]
            sig=sha(raw(sorted(rows)))
            assert sig not in repeat;repeat.add(sig)
            i,j,k=list(permutations(range(3)))[n%6]
            d=n%2;f=n%4
            def entry(label,a,b,c0,rel,guard,dom,fold,alarm):
                r0=[rel,guard,dom,fold]
                q=[QIDS[u]if u>=0 else -1 for u in (a,b,c0)]+[t[v]for t,v in zip(mapping,r0)]
                return [label,q,alarm,[a,b,c0]+r0]
            tasks=[entry('single',i,-1,-1,0,int(n%3==1),d,f,w[3]),entry('double',j,k,-1,(1,2,3,4)[n%4],int(n%3!=1),1-d,(f+n//3)%4,w[3]),entry('together',i,j,k,1+n%3,2+(n//2)%2,d,n%3,w[3])]
            for alarm in (0,1):tasks.append(entry('switch'+str(alarm),j,k,i,5,2+n%2,1-d,f,alarm))
            samples.append([w,tasks])
            history.extend([[g,t[0],t[1],t[2]]for t in tasks])
        frames.append(samples)
    return allocation,frames,history
def manufacture():
    a,b,t=structure()
    assert len(b)==240 and len(t)==21600
    cfg=dict(allocation=put(OUT/'allocation.json',a),questions=put(OUT/'questions.gz',t),worlds=put(OUT/'frames.gz',b),source={k:fh(k)for k in ['compose_design.py','compose_submit.py','compose_grade.py','COMPOSITION.md','weak_vm.py','api.py','cpu.py','integer_check.py','tournament-lock.json','tournament-account.json','tournament-verified.json']},inputs={k:fh(D/'weak'/k)for k in ('evidence-map.json','values2.json','weak-lock.json')},modes={k:fh(HOME/k/'done.json')for k in OPTIONS},n=21600,doses=STEPS,at=now())
    print(put('composition-lock.json',cfg))
if __name__=='__main__':
    with job('compose-design'):manufacture()
