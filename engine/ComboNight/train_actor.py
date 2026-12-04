"""World-disjoint supervised actor checkpoints with exact optimizer and sampler recovery."""
from actor_net import *
from collections import Counter
try:import orjson;loads=orjson.loads
except ImportError:loads=json.loads
device="cuda" if torch.cuda.is_available() else "cpu"
torch.set_num_threads(1)
class Samples:
    def __init__(self,paths,cache):
        self.shards=[];self.counts=Counter();self.worlds=set()
        for shard,path in enumerate(paths):
            if shard%128==0:print("loading actor labels",path.parent,shard,len(paths),flush=True)
            b=loads(gzip.decompress(path.read_bytes()));self.counts.update(b["counts"]);self.counts["fights"]+=b["fights"]
            self.worlds.update(w["world"] for w in b["worlds"])
            rows=[r for w in b["worlds"] for r in w["rows"]]
            if not rows:continue
            cards,enemies=[cache[name].intern(arr) for name,arr in (("c",b["cards"]),("e",b["enemies"]))]
            n=len(rows);nc=max(1,max(len(r[5]) for r in rows));ne=max(1,max(len(r[6]) for r in rows))
            ca=np.zeros((n,nc),np.int32);ea=np.zeros((n,ne),np.int32);order=np.full((n,nc),-1,np.int16);tg=order.copy();g=np.empty((n,12),np.int16)
            for i,r in enumerate(rows):
                c=len(r[5]);e=len(r[6]);ca[i,:c]=cards[r[5]];ea[i,:e]=enemies[r[6]];order[i,:c]=r[9];tg[i,:c]=r[10];g[i]=r[4]
            self.shards.append((ca,ea,g,order,tg))
        self.weights=np.asarray([len(s[0]) for s in self.shards]);self.weights=self.weights/self.weights.sum()
class Table:
    def __init__(self,n):self.rows=[(0,)*n];self.lookup={self.rows[0]:0}
    def intern(self,rows):
        result=[]
        for row in rows:
            k=tuple(row)
            if k not in self.lookup:self.lookup[k]=len(self.rows);self.rows.append(k)
            result.append(self.lookup[k])
        return np.array(result,np.int32)
def tensors(s,idx,cache):
    if isinstance(s[0],torch.Tensor):
        if isinstance(idx,np.ndarray):idx=torch.as_tensor(idx,device=device)
        ca,ea,g,o,t=[a[idx] for a in s]
    else:ca,ea,g,o,t=[torch.as_tensor(a[idx],device=device) for a in s]
    return cache[0][ca.long()],cache[1][ea.long()],g.float(),o,t.long()

def resident(samples):
    if device!="cuda" or not os.getenv("REP12B_QUIET"):return False
    bytes_needed=sum(a.nbytes for shard in samples.shards for a in shard)
    if bytes_needed>torch.cuda.mem_get_info()[0]//3:return False
    for i,shard in enumerate(samples.shards):
        samples.shards[i]=tuple(torch.as_tensor(a,device=device) for a in shard)
    return True
def objective(model,pack,report=False):
    c,e,g,order,target=pack;u,t,p=model(c,e,g);active=c[:,:,0]!=0;used=order>=0
    alive=(e[:,:,0]!=0)&(e[:,:,2]>0);tm=(target>=0)&used&alive.gather(1,target.clamp_min(0));pm=(used[:,:,None]&used[:,None,:])&(order[:,:,None]<order[:,None,:])
    # Both pair directions receive the same loss by antisymmetry.
    binary=F.binary_cross_entropy_with_logits(u,used.float(),reduction="none")
    uc=(binary*active).sum();tc=(-t.log_softmax(-1).gather(-1,target.clamp_min(0).unsqueeze(-1)).squeeze(-1)*tm).sum()
    pc=(F.softplus(-p)*pm).sum();den=[active.sum(),tm.sum(),pm.sum()]
    loss=uc/den[0].clamp_min(1)+tc/den[1].clamp_min(1)+pc/den[2].clamp_min(1)
    if not report:return loss
    hand=active&(c[:,:,3]==0)
    return torch.stack([uc,tc,pc,*den,((u>=0)==used).logical_and(active).sum(),((t.argmax(-1)==target)&tm).sum(),((p>0)&pm).sum(),(((u>=0)==used)|~hand).all(1).sum(),u.new_tensor(len(u))])
@torch.no_grad()
def evaluate(m,dev,tab):
    total=np.zeros(11);pending=[]
    def collect():
        for r in torch.stack(pending).cpu().numpy():total[:]+=r
        pending.clear()
    for s in dev.shards:
        for i in range(0,len(s[0]),192):
            pending.append(objective(m,tensors(s,slice(i,i+192),tab),True))
            if len(pending)==12:
                collect()
                if os.getenv("REP12B_QUIET") and device=="cuda":time.sleep(.072)
    if pending:collect()
    losses=total[:3]/np.maximum(1,total[3:6])
    return dict(use_bce=losses[0],target_ce=losses[1],order_bce=losses[2],loss=float(losses.sum()),use_acc=total[6]/total[3],target_acc=total[7]/max(1,total[4]),order_acc=total[8]/max(1,total[5]),hand_set_exact=total[9]/total[10],decisions=int(total[10]))
def save_pt(p,state):
    temp=p.with_suffix(".tmp");torch.save(state,temp);sharing_retry(os.replace,temp,p)
def train(tag,folder,n,steps,init=None):
    from quiet_training import plan
    steps,init=plan(tag,steps,init)
    start=time.time();source=DATA/folder
    paths=sorted((source/"train").glob("*.gz"))[:n];dp=sorted((source/"dev").glob("*.gz"))
    assert len(paths)==n and dp
    catalog={"c":Table(12),"e":Table(8)};train=Samples(paths,catalog);dev=Samples(dp,catalog)
    assert train.worlds.isdisjoint(dev.worlds)
    tab=[torch.tensor(catalog[k].rows,device=device,dtype=torch.float32) for k in ("c","e")]
    rng=np.random.default_rng(12120);torch.manual_seed(12120);m=Actor().to(device)
    if init:m.load_state_dict(torch.load(MODEL/(init+"-best.pt"),map_location=device,weights_only=False)["model"])
    opt=torch.optim.AdamW(m.parameters(),lr=.001 if init is None else .0005)
    last=MODEL/(tag+"-last.pt");best=1e9;history=[];first=0
    if last.exists():
        s=torch.load(last,map_location=device,weights_only=False);m.load_state_dict(s["model"]);opt.load_state_dict(s["optimizer"]);rng.bit_generator.state=s["sampler"];first=s["step"];best=s["best"];history=s["history"]
    placed=[resident(dev),resident(train)]
    stamp=time.time();batch=96;losses=[]
    prior_seconds=history[-1]["seconds"] if history else 0
    eval_time=sum(row.get("validation_seconds",0) for row in history)
    from quiet_mode import pace
    paced=time.perf_counter()
    for step in range(first+1,steps+1):
        paced=pace(paced)
        s=train.shards[rng.choice(len(train.shards),p=train.weights)];idx=rng.integers(len(s[0]),size=batch)
        loss=objective(m,tensors(s,idx,tab));opt.zero_grad();loss.backward();torch.nn.utils.clip_grad_norm_(m.parameters(),5);opt.step();losses.append(loss.detach())
        if step%256 and step!=steps:continue
        check=time.perf_counter();metric=evaluate(m,dev,tab);eval_time+=time.perf_counter()-check
        row=dict(step=step,dev=metric,train_loss=float(torch.stack(losses).mean()),seconds=prior_seconds+time.time()-stamp,validation_seconds=time.perf_counter()-check);losses=[]
        history.append(row);better=metric["loss"]<best;best=min(best,metric["loss"])
        state=dict(model=m.state_dict(),optimizer=opt.state_dict(),sampler=rng.bit_generator.state,step=step,best=best,history=history,source=folder,parent=init)
        if better:save_pt(MODEL/(tag+"-best.pt"),state)
        if step in (4096,8192,16384,steps):save_pt(MODEL/f"{tag}-{step}.pt",state)
        write(OUT/(tag+"-curve.json"),dict(rows=history,train=dict(train.counts),dev=dict(dev.counts),worlds=[len(train.worlds),len(dev.worlds)],parameters=sum(p.numel() for p in m.parameters()),batch=batch,load_seconds=stamp-start,train_seconds=prior_seconds+time.time()-stamp,device=device,resident_dev_train=placed,validation_seconds=eval_time))
        save_pt(last,state)
        print(tag,step,metric["loss"],flush=True)
if __name__=="__main__":train(sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]),sys.argv[5] if len(sys.argv)>5 else None)
