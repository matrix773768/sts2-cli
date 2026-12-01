"""Closed-form finite-horizon lambda-returns on a sequential double-Boss fixture."""
from collections import Counter
from learning import Path,prior,credit,center,save
import argparse
import numpy as np

def lambda_return(t,stop,values,rewards):
    result=0.
    subtotal=0.
    for end in range(t+1,stop+1):
        subtotal+=rewards[end-1]
        weight=.95**(end-t-1)*(1. if end==stop else .05)
        result+=weight*(subtotal+values[end])
    return result-values[t]

def run(out):
    # Map -> first boss -> two reward decisions -> map -> second boss -> Victory.
    flags=[0,1,1,0,0,0,1,1]
    values=np.array([.6,.1,.4,.8,1.,1.3,.75,1.65,0.])
    rewards=np.array([.02,0.,1.5,0.,0.,.02,0.,4.])
    def frame(i):
        return [(prior.COMBAT if flags[i] else -1,),None,None,None,0,0.,values[i],rewards[i],0.]
    def case(act):
        rows=[frame(i) for i in range(len(flags))]
        facts=[[40 if i<6 else 41,3 if i<6 else 4,i in (0,5),44-i,80,.6] for i in range(len(flags))]
        meta=dict(status="Victory",valid=True,facts=facts,acts=[act]*len(rows),task="A",reward=rewards.sum(),final_hp=35)
        spans=credit(rows,meta)
        expected={}
        for t in (1,2,6,7):expected[t]=lambda_return(t,5 if t<3 else len(rows),values,rewards)
        idx=[0,3,4,5,len(rows)]
        vr=values[idx]; rr=[rewards[a:b].sum() for a,b in zip(idx,idx[1:])]
        for j,t in enumerate(idx[:-1]):expected[t]=lambda_return(j,len(rr),vr,rr)
        err=max(abs(rows[i][8]-a) for i,a in expected.items())
        assert err<1e-12
        return rows,spans,meta,err
    pool=[]
    last={}
    for act,n in [(1,31),(2,32)]:
        for _ in range(n):
            rows,spans,meta,err=case(act)
            pool+=spans
        last[act]=(rows,np.array([r[8] for r in rows]))
    report=center(pool)
    for act,(rows,old) in last.items():
        expected=old.copy()
        if act==2:
            expected[1]-=.95*old[2]
            expected[2]-=old[2]
        assert np.allclose(expected,[r[8] for r in rows],rtol=0,atol=1e-12)
    try:credit([],dict(status="Truncated",valid=False))
    except ValueError:truncated=True
    else:raise AssertionError("censored trajectory accepted")
    save(out,dict(max_lambda_return_error=err,act_centering=report,truncation_rejected=truncated))
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("out",type=Path)
    run(p.parse_args().out)
