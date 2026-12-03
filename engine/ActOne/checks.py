"""Structural tests use the frozen model and pre-action public data, independent of win labels."""
import numpy as np
import torch
from learning import D, MODELS, OUT, Value, packed, save
from features import Family
from produce import DATA,zipped
def checks():
    row=next(r for r in zipped(next((DATA/"pilot").glob("*.gz")))["rows"] if r["fork"] is None)
    menu=next(z for z in row["rows"] if z["opts"])
    s=menu["opts"][0];f=Family(row["cards"],row["maps"])
    states=[f.state(x) for x in menu["opts"]]
    spoof=f.state(dict(s,world=999,seed=999,rng="poison",future_rewards="poison",draw_order="poison"))
    f.finish()
    X=packed([(f,states[0])],"cpu");Xbad=packed([(f,spoof)],"cpu")
    assert all(torch.equal(x,y) for x,y in zip(X,Xbad))
    result={}
    for arm in "BC":
        model=Value();model.load_state_dict(torch.load(MODELS/(arm+"-best.pt"),map_location="cpu",weights_only=False)["model"])
        pre=[];hook=model.boss_read.register_forward_pre_hook(lambda mod,inputs:pre.append(inputs[0].detach().clone()))
        logit=model(*X)
        ix=torch.arange(X[0].shape[1]-1,-1,-1)
        perm=[x[:,ix] if i<3 else x for i,x in enumerate(X)]
        perm_error=float((model(*perm)-logit).abs().detach());assert perm_error<2e-5
        dup=[torch.cat([x,x[:,:1]],1) if i<3 else x for i,x in enumerate(X)]
        repeat_change=float((model(*dup)-logit).abs().detach());assert repeat_change>1e-7
        bx=X.copy();bx[6]=(X[6]+1)%4096;model(*bx)
        boss_change=float((pre[-1][:,D:2*D]-pre[0][:,D:2*D]).abs().max());assert boss_change>1e-7
        hook.remove()
        # Cut the indirect path through the boss. Differentiate the node output alone.
        fix=model.boss_read.register_forward_hook(lambda m,i,o:torch.zeros_like(o))
        seen=[];tap=model.node.register_forward_hook(lambda m,i,o:seen.append(o))
        model(*X);grad=torch.autograd.grad(seen[0].square().sum(),model.node_key.weight)[0].abs().max().item()
        fix.remove();tap.remove();assert grad>1e-7
        cut=X.copy();cut[4]=X[4].clone();cut[4][:,0]=0
        edge_change=float((model(*cut)-logit).abs().detach());assert edge_change>1e-7
        rooms=X.copy();rooms[3]=X[3].clone()
        # Exchange two different room types at different depths while retaining physical edges.
        a=rooms[3][0];pair=next(((i,j) for i in range(a.shape[0]) for j in range(i+1,a.shape[0]) if a[i,0,0]!=a[j,0,0]))
        i,j=pair;a[i,0,0],a[j,0,0]=a[j,0,0].clone(),a[i,0,0].clone()
        order_change=float((model(*rooms)-logit).abs().detach());assert order_change>1e-7
        timing={}
        for size,samples in [("one",[(f,states[0])]),("menu",[(f,s) for s in states])]:
            xx=packed(samples,"cpu");intervals=[]
            with torch.inference_mode():
                for _ in range(104):
                    prof=[];model(*xx,profile=prof);intervals.append([(prof[k][1]-prof[k-1][1])/1000 for k in range(1,len(prof))])
            timing[size]=dict(shapes=[list(x.shape) for x in xx],p50_us=dict(zip(("entities","boss","node_read","dag","head"),np.median(intervals[4:],axis=0).tolist())),
                full_p95_us=float(np.quantile(np.sum(intervals[4:],axis=1),.95)))
        result[arm]=dict(permutation_max_abs_logit=perm_error,repeat_logit_delta=repeat_change,boss_conditioned_read_max_abs=boss_change,
            direct_node_key_gradient=grad,edge_logit_delta=edge_change,order_logit_delta=order_change,hidden_metadata_identical=True,timing=timing)
    save(OUT/"architecture-checks.json",result)
if __name__=="__main__":checks()
