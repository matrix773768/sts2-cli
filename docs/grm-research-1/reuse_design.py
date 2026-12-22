"""Reuse curriculum; new observations and queries, no main challenge dependencies."""
from lab import *
import lesson5 as f
U=D/'reuse'
SOLVERS=['old4','new4','slow4','old9','new9','slow9','equal','prior','soft','hard']
PUBLIC=['familiar','oldgap','course','fresh']
COMBINED=['rescue','shortest']
def produce():
    import tournament as t
    prior=[f.check_lock()[0],f.validate()[0][0],t.s.dataset(*t.s.SETTINGS)[0],t.setup()[0]]
    used={(a[0],a[-2])for seq in prior for a in seq}
    book=f.strict()
    fresh=[k for k in range(len(f.forms(5))) if (5,k)not in used and book[5,k]==(k,0)]
    assert len(fresh)==20
    phases=js('five-lock.json')['order'][2:]
    phases[-2][2]=phases[-2][2][:12]
    phases.append([5,'fresh',fresh])
    order=[(k,t,p,i)for k,t,j in phases for p in j for i in range(16)]
    rng=np.random.default_rng(22001673)
    rng.shuffle(order)
    assert len(order)==2256
    pos=np.stack([rng.permutation(8) for _ in order])
    x=rng.integers(0,8,(len(order),8,144),np.int32)
    x[:,:,80:]=rng.integers(0,15,(len(x),8,64),np.int32)
    for v in x:
        seen=set()
        for j in range(144):
            while v[:,j].tobytes()in seen:v[:,j]=rng.integers(0,8 if j<80 else 15,8,np.int32)
            seen.add(v[:,j].tobytes())
    y=np.stack([f.exact(f.forms(k)[p],ids[:k],a)for(k,t,p,i),ids,a in zip(order,pos,x)])
    return order,pos,x,y
def record():
    from integer_check import truth_all
    q,pos,x,y=produce()
    truth_all((q,[j[:r[0]].tolist()for j,r in zip(pos,q)],x,y))
    files='REUSE.md reuse_design.py reuse_fit.py reuse_score.py five-lock.json five_fit.py lesson5.py inverse_fit.py inverse_search.py inverse_net.py inverse_domain.py integer_check.py lab.py tournament-lock.json'.split()
    cfg=dict(proof={k:fh(k)for k in files},parents={i:fh(D/f'inverse-fit/extend/{i}/32768.pt')for i in f.IDS},solvers=SOLVERS,extra=COMBINED,score=PUBLIC,support=save_np(U/'questions.npz',x=x[:,:,:16],y=y[:,:16]),index=put(U/'layout.json',q),answers=save_np(U/'scoring.npz',pos=pos,x=x,y=y),count=len(q),at=now())
    print(put('reuse-lock.json',cfg),Counter(w[1]for w in q))
def check():
    cfg=js('reuse-lock.json')
    assert all(fh(k)==v for k,v in cfg['proof'].items())
    assert cfg['support']==fh(U/'questions.npz')
    return cfg
if __name__=='__main__':
    with job('reuse-plan'):record()
