"""Differential checks on freshly generated trajectories using the pinned reference functions."""
import argparse
from collections import Counter
import ast
import gzip
import json
import types
from learning import *
ROOT=HERE.parents[2]
EXE=ROOT/"rep5-work/target/release/rep4a1.exe"
PARENT=ROOT/"rep4b1-work/ready-best/latest.pt"
from train_support import file_hash
import online_pool

def reference(module,names,extra):
    import hashlib
    p=ROOT/"rep5-upstream/python/sts2rl"/(module+".py")
    data=p.read_bytes()
    expected={"train":"e36999e877ce0cd7f8e28e0b800493e127c5ae4c","actor":"4d41f672a66fe26295597eac7a7995ed29104f01"}
    assert hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()==expected[module]
    funcs=[n for n in ast.parse(p.read_text(encoding="utf8")).body if isinstance(n,ast.FunctionDef) and n.name in names]
    assert len(funcs)==len(names)
    ns=dict(np=np,**extra)
    exec(compile(ast.Module(body=funcs,type_ignores=[]),str(p),"exec"),ns)
    return types.SimpleNamespace(**{k:ns[k] for k in names})

def verify(out,checkpoint):
    from rollout import Rollout
    db,net,_,_=boot("B2")
    old=torch.load(PARENT,map_location="cpu",weights_only=False)
    net.load_state_dict(old["model"])
    heads=Heads(net)
    if checkpoint:net.load_state_dict(torch.load(checkpoint,map_location="cpu",weights_only=False)["model"])
    net.eval()
    net.export(out,db)
    src=reference("train",["gae","gae_macro","fight_cuts","fight_spans","fight_end_center"],
        dict(DecisionKind=types.SimpleNamespace(MAP=1),MODE_RUN=1))
    labels=reference("actor",["future_labels","combat_aux_labels"],dict(_enemy_left=lambda obs:obs.left))
    refnet=None
    if not checkpoint:
        _,refnet,_,_=boot("B2")
        refnet.load_state_dict(old["model"])
        refnet.eval()
        refnet.emb=nn.Embedding.from_pretrained(F.pad(refnet.emb.weight.detach(),(0,0,0,11)),freeze=True)
    fixed=json.loads(gzip.decompress(online_pool.FIXED.read_bytes()))["roots"]
    roots=[next(r for r in fixed if r["boss"]==i) for i in (1,2,3)]
    jobs=[dict(task="A",seed=81433001+i) for i in range(6)]+[dict(**r,task="C") for r in roots]
    temp=1.5 if checkpoint else 1.
    for i,j in enumerate(jobs):j.update(sample=True,prune=bool(checkpoint),temperature=temp,rng=43012+i,audit_menu=True)
    w=Workers(EXE,EXP.parent,out,2)
    mask=np.asarray([r[1] for r in db["rows"]])
    errors=Counter()
    counts=Counter()
    eps=[]
    native=[]
    gaes=[]
    returns=[]
    cuts=[]
    spans=[]
    traj=[]
    try:
        w.publish()
        result,shards=run_jobs(w,jobs)
        for d in shards:
            reader=prior.Reader(d/"rollout.bin")
            for r in read(d/"episodes.json"):
                if not r["valid"]:continue
                n=r["steps"]
                ep=[reader.frame(mask) for _ in range(n)]
                spans+=credit(ep,r)
                inc=np.array([x[0][0]==prior.COMBAT for x in ep])
                facts=np.asarray(r["facts"])
                header=np.zeros((n,24),int)
                for k,x in [(1,facts[:,2]),(6,r["acts"]),(7,facts[:,0]),(11,inc),(23,facts[:,1])]:header[:,k]=x
                vals=np.asarray([x[6] for x in ep],np.float32)
                rewards=np.asarray([x[7] for x in ep],np.float32)
                c=src.fight_cuts(header,True)
                a,v=src.gae(vals,rewards,1.,.95,c)
                src.gae_macro(vals,rewards,~inc,.95,a,v)
                traj.append(dict(mode=int(r["task"]!="C"),ragged=types.SimpleNamespace(header=header)))
                cuts.append(c);gaes.append(a);returns.append(v)
                obs=[types.SimpleNamespace(header=h,hp=f[3],max_hp=f[4],left=f[5],done=False,stuck=False) for h,f in zip(header,facts)]
                end=types.SimpleNamespace(done=True,victory=r["status"]!="Death",hp=r["final_hp"])
                _,y=labels.future_labels(obs,vals,rewards,0.,end,12)
                _,win,hp=labels.combat_aux_labels(obs,end)
                expected=np.column_stack((win,hp,y))
                errors["labels"]=max(errors["labels"],float(abs(expected-np.array([x[11] for x in ep])).max()))
                if r["task"]!="C":
                    floors=np.r_[facts[:,0],r["floor"]]
                    diff=np.diff(np.maximum.accumulate(floors))*.02
                    for i in range(n):
                        if inc[i] and (i==n-1 or not inc[i+1] or (header[i,7],header[i,23])!=(header[i+1,7],header[i+1,23])):
                            if i<n-1 or end.victory:diff[i]+=[0.,.5,.5,1.5,0.][header[i,23]]
                    if r["status"]=="Victory":diff[-1]+=4
                    errors["reward"]=max(errors["reward"],float(abs(diff-rewards).max()))
                eps.append(ep)
                native+=r["menus"]
                counts[r["task"]]+=n
            assert reader.pos==len(reader.data)
        center(spans)
        src.fight_end_center(traj,gaes,returns,cuts,.95)
        rows=sum(eps,[])
        errors["gae"]=float(abs(np.array([x[8] for x in rows])-np.concatenate(gaes)).max())
        assert max(errors.values())<1e-5,errors
        corpus=Rollout([x[1] for x in rows],net.mode,"cuda",True,False)
        with torch.no_grad():
            for ids in torch.arange(len(rows)).split(128):
                d=corpus.select(ids)
                group=torch.tensor([2 if rows[i][9]=="C" else int(rows[i][0][0]!=prior.COMBAT) for i in ids],device="cuda")
                logits,lp,values,_=heads.forward(d,group,temp)
                for key,x,y in (("logits",logits,np.concatenate([native[i][0] for i in ids])),
                                ("lp",lp,np.log(np.concatenate([native[i][1] for i in ids]))),
                                ("values",values,[native[i][2] for i in ids]),
                                ("probability",lp.exp(),np.concatenate([native[i][1] for i in ids]))):
                    errors[key]=max(errors[key],float(abs(x.cpu().numpy()-y).max()))
                if refnet:
                    ol,op,ov,_=refnet(d,direct_actor=True,ordered_pool=True)
                    errors["migration"]=max(errors["migration"],(lp-op).abs().max().item(),(values-ov).abs().max().item())
                offset=0
                for j,i in enumerate(ids):
                    l,p,v,actions,aux=native[i]
                    assert np.array_equal(actions,rows[i][1].act)
                    size=len(l)
                    assert np.argmax(l)==logits[offset:offset+size].argmax().item()
                    all_aux=torch.cat([heads.future[offset:offset+size].flatten(),heads.classes[j].flatten(),heads.outcome[j]])
                    errors["native_aux"]=max(errors["native_aux"],float(abs(all_aux.cpu().numpy()-np.asarray(aux)[:,0]).max()))
                    offset+=size
        assert max(errors.values())<4e-5,errors
        hidden=dict(**roots[0],task="C",rng=2991,sample=False,hidden_test=True)
        result,_=run_jobs(w,[hidden])
        assert result[0]["hidden_test"]
        controls={}
        if checkpoint:
            sd=torch.ones(5,device="cuda")
            opt=torch.optim.Adam(net.parameters(),lr=.05)
            invalid=list(rows[0])
            invalid[5]=float("nan")
            try:update(heads,opt,[invalid],sd,temp)
            except ValueError as e:
                if "nonfinite rollout" not in str(e):raise
                controls["nonfinite_rejected"]=True
            else:raise AssertionError("nonfinite data admitted")
            saved=[p.detach().clone() for p in net.parameters()]
            def corrupt(grad):return torch.full_like(grad,float("nan"))
            handle=net.logit.weight.register_hook(corrupt)
            try:update(heads,opt,rows,sd,temp)
            except RuntimeError as e:
                if "non-finite" not in str(e):raise
                controls["nonfinite_gradient_rejected"]=True
            else:raise AssertionError("invalid gradient admitted")
            handle.remove()
            assert all(torch.equal(x,p) for x,p in zip(saved,net.parameters()))
            probe=update(heads,opt,rows*4,sd,temp)
            assert probe["epochs"]==1 and probe["metrics"]["kl"]>.045,probe
            controls["kl_stop"]=probe
        save(out/"verification.json",dict(rows=counts,max_error=errors,hidden=result,menus=len(rows),
                                         candidates=sum(len(r[0]) for r in native),greedy_disagreements=0,controls=controls))
    finally:w.close()

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--checkpoint",type=Path)
    args=p.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    verify(args.out,args.checkpoint)
