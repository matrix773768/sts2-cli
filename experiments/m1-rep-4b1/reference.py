"""Independent double B2 forward with fresh double denominators and per-menu log_softmax."""
from accept import *
from paths import FORMS

@torch.no_grad()
def reference(net,d):
    n=len(d["identity"])
    bags=F.embedding_bag(d["ids"],net.emb.weight,d["offsets"],mode="sum",per_sample_weights=d["weights"].double(),include_last_offset=True)
    identity,mech=net.static(d["identity"],d["static"])
    num=d["num"].double()
    raw=torch.cat((num,mech),1)
    independent=(identity+net.cat(bags[:n])+net.numerical(num)+net.mechanism(mech)).tanh()
    src,dst=d["link"].T
    x=independent+.5*net.residual(independent+net.parent*base.aggregate(independent[src],dst,n)/d["degree"].double()).tanh()
    groups=d["groups"]
    count=groups.bincount(minlength=7*d["size"]).double()[:,None]
    pool=base.aggregate(x,groups,len(count))/count.clamp_min(1).sqrt()
    ctx=torch.cat((pool,count.log1p()),1).reshape(d["size"],-1)
    role=F.pad(torch.cat((x,raw),1),(0,0,1,0))
    owner=d["action_owner"]
    mix=(net.action(bags[n:])+net.source(role[(d["src"]+1).clamp_min(0)])+
        net.target(role[(d["tgt"]+1).clamp_min(0)])+net.global_action(net.actor_ctx(ctx))[owner])
    actor=net.actor(mix.tanh()).tanh()
    li=net.logit(actor).flatten()
    lp=torch.cat([menu.log_softmax(0) for menu in li.split(d["menu_norm"].long().flatten().tolist())])
    public=base.aggregate(raw,d["owner"],d["size"])/d["owner"].bincount()[:,None]
    avg=base.aggregate(actor,owner,d["size"])/d["menu_norm"]
    val=net.value(net.critic(torch.cat((net.value_ctx(ctx),avg,public),1)).tanh())
    return tuple(t.numpy() for t in (li,lp,val))

@torch.no_grad()
def compare():
    configure()
    db=read(WORK/"dataset.json")
    rows=pickle.loads((OUT/"selected.pkl").read_bytes())
    records=[r[1] for r in rows]
    cp=load(RUN/"latest.pt")
    cpu=Policy("B2",db["rows"],2*len(db["kinds"])).double().eval()
    cpu.load_state_dict(cp["model"])
    gpu=network("B2",db,"cuda").eval()
    gpu.load_state_dict(cp["model"])
    corp=Rollout(records,"B2","cpu",True,False)
    cuda=Rollout(records,"B2","cuda",True,False)
    native_rows=[json.loads(l) for l in (OUT/"latest-pred.jsonl").read_bytes().splitlines()]
    all_ref=[[],[],[]]
    for ids in torch.arange(len(rows)).split(96):
        for k,a in enumerate(reference(cpu,corp.select(ids))):all_ref[k].append(a)
    li,lp,val=[np.concatenate(a) for a in all_ref]
    edge=np.r_[0,np.cumsum([r.m for r in records])]
    selected=edge[:-1]+[r[4] for r in rows]
    def stats(l,p,v):
        return dict(logit=summary(abs(l-li)),full_lp=summary(abs(p-lp)),ratio=summary(abs(np.expm1(p-lp))),
            selected_lp=summary(abs((p-lp)[selected])),value=summary(abs(v-val).flatten()),fault_lp_delta=float((p-lp)[selected[783]]))
    result={}
    l=np.concatenate([r["logits"] for r in native_rows])
    p=np.log(np.concatenate([r["prob"] for r in native_rows]))
    result["rust"]=stats(l,p,np.array([r["values"] for r in native_rows]))
    for name,fixed in (("cuda_old",False),("cuda_ordered",True)):
        torch_rows=[[],[],[]]
        for ids in torch.arange(len(rows)).split(768):
            for k,t in enumerate(gpu(cuda.select(ids),direct_actor=True,ordered_pool=fixed)[:3]):
                torch_rows[k].append(t.double().cpu().numpy())
        result[name]=stats(*[np.concatenate(a) for a in torch_rows])
    result["fault_reference"]=dict(logits=li[edge[783]:edge[784]].tolist(),selected_lp=float(lp[selected[783]]),values=val[783].tolist())
    return result
if __name__=="__main__":
    save(HERE/"fp64.json",compare())
