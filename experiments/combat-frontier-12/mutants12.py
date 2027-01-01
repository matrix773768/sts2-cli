"""Post-fit destructive readout probes, target/clock/constraint, and real hand eligibility."""
from review12 import *
from measures12 import stats
from questions12 import Q
from checks12 import exercise,enforce
import copy
@torch.inference_mode()
def run():
    nm,t=data('ability','dev')
    choose=[i for i,x in enumerate(nm)if x[1]=='C'and t['x'][i,1,1]==1]
    ix=choose[:32];assert ix
    x=t['x'][ix];z=t['z'][ix]
    rc=[]
    for tag in ('KB','numbers','mean','auxiliary'):
        m=model(W/f'models/{tag}_120_full')
        def effect(inputs,answers,second):
            q=torch.tensor([[net.encode(q) for q in inputs]]*len(ix),dtype=torch.float32)
            a=answers.expand(len(ix),-1,-1)
            b=second.expand(len(ix),-1,-1)
            reference=m(x,z,q,override=a)
            compare=m(x,z,q,override=b)
            flipped=m(x,z,q.flip(1),override=a.flip(1))
            sync=(reference['mu']-flipped['mu']).abs().max().item()*80
            assert sync<.0002
            def width(k):return float((reference[k]-compare[k]).abs().max())
            return [width('bound'),width('z'),width('mu')*80,sync]
        standard=net.prior.THRESH+((9,9,0),)
        left,right=[torch.tensor(u).view(1,7,1)*torch.tensor([1.,1/3,1/9])for u in ([1.,1.,0.,0.,0.,0.,0.],[1.,0.,0.,1.,0.,0.,0.])]
        assert torch.equal(left.mean(1),right.mean(1))
        f=effect([Q(1,'joint',0,*t)for t in standard],left,right)
        got={'old':f}
        a=Q(1,'joint',0,6,5);groups=dict(target=a._replace(target=1),time=a._replace(horizon=4),constraint=a._replace(reserve=1))
        for k,q in groups.items():
            u=left[:,1:3]
            got[k]=effect([a,q],u,u.flip(1))
        print(tag,got,flush=True)
        for v in got.values():
            if tag in ('mean','auxiliary'):assert max(v[:3])<.0002
            else:assert v[0]>1.e-7 and v[2]>1.e-5
        rc.append([tag,got])
    # Invariance under reordering is not expected for a permutation of a known draw order.
    v=read(W/'review/retrieve10.gz')[0];b,u=[r['b']['b'] for r in v['pair']]
    boards=[]
    for order in ([b['top'][0],u['top'][0]],[u['top'][0],b['top'][0]]):
        br=copy.deepcopy(b);br['top']=order
        boards.append(br)
    assert net.queries(boards[0])[6]!=net.queries(boards[1])[6]
    a,q=[net.features(bb,())[0]for bb in boards];assert a!=q
    synthetic=exercise(lambda v:enforce(v==a),[q],[a])
    bb=copy.deepcopy(b);bb['hand'][0]['cost']+=1
    assert net.features(bb,())!=net.features(b,())
    neg=exercise(lambda r:enforce(abs(r)<.0002),[rc[0][1]['old'][2]],[rc[0][1]['old'][3]])
    save(W/'review/swaps.json',dict(rows=ix,learned=rc,position=synthetic,wrong_binding=neg))
if __name__=='__main__':run()
