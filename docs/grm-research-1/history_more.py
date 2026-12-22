"""Factorial short switch study and an explicitly constrained input-row update."""
from history_run import *
TREAT={'mix':(.004,.2,1024),'mixfloor':(.00016,.2,1024),'rl':(.004,0.,1024),'rlfloor':(.00016,0.,1024),'token':(.004,1.,2048),'tokenfast':(.02,1.,2048)}
def token(p,items,rows,name,rate,limit):
    # AdamW keeps the original full parameter group. Undo all changes outside the active coordinates.
    net,opt=restore(p)
    base={k:v.detach().clone()for k,v in net.named_parameters()}
    ids=sorted(set(q[0]for q,w,y in items[1]))
    assert len(ids)==2
    bank=select(p,items,'old')
    opt.param_groups[0]['lr']=rate
    data=expose(p,rows)
    t=time.time();prev=0;mon=[];records=[]
    v=H/name
    for u in STEPS:
        if u>limit:break
        for j in range(prev,u):
            mon.append(p.runstep(net,opt,bank,3,j,items[0],.25,1.,24,False))
            with p.torch.no_grad():
                replacement=net.w0[:,ids].clone()
                for k,x in net.named_parameters():x.copy_(base[k])
                net.w0[:,ids]=replacement
        z=probe(p,net,data,list(map(len,rows)))
        if u:
            f=v/f'{u}.pt'
            if not f.exists():put(f,p.serialize(p.checkpoint(net,opt,3,u,dict(pinned=ids))))
        if not (v/f'{u}.npz').exists():save_np(v/f'{u}.npz',**z)
        records.append(dict(arm=name,step=u,lr=rate,review='old',seed_order=list(net.seeds),old=z['old'].mean(),new=z['new'].mean(),both=z['grid'][:,:,1:,:].all(-1).mean(),maxmin=z['grid'][:,:,1:,:].mean(),digest=p.digest(net)))
        prev=u;safety()
        if u in (256,1024,2048):print(name,u,round(records[-1]['new'],4),round(records[-1]['both'],4),flush=True)
    put(v/'trace.gz',mon);put(v/'summary.json',records)
    print(name,round(time.time()-t,1),flush=True)
if __name__=='__main__':
    with job('more-'+sys.argv[1]):
        assert pins()==js('historic-inputs-v2.json')
        p=engine();items=prepare(p);rows=panels()
        for k in sys.argv[1:]:
            if (H/k/'summary.json').exists():continue
            lr,ratio,limit=TREAT[k]
            if k.startswith('token'):token(p,items,rows,k,lr,limit)
            else:one(p,items,rows,k,lr,'old',limit,ratio)
