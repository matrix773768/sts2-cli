"""Throughput only. Scrambled targets on development inputs. No retained candidate or scores."""
from lab import *
from flat import *
from cpu import run
from lesson import expert
def tick():
    torch.cuda.synchronize()
    return time.perf_counter()
def main():
    seed_all(123456)
    r=np.random.RandomState(9283)
    z=unpack(D/'visible/development.gz')
    v=sum(z['panel'].values(),[])
    r.shuffle(v)
    # Meaningless randomly permuted action names, no performance measurement.
    remap=r.permutation(NUM)
    rows=[(q,w[3],remap[list(expert(Question(*q),w[3]))])for q,w,y in v]
    dev='cuda'
    u=inputs(rows,dev)
    net=Flat().to(dev)
    opt=torch.optim.AdamW(net.parameters(),lr=.001,fused=True)
    def one(b):
        a=torch.randint(len(rows),(b,),device=dev)
        opt.zero_grad(set_to_none=True)
        loss=net(*(x[a] for x in u));loss.backward()
        torch.nn.utils.clip_grad_norm_(net.parameters(),1.)
        opt.step()
    perf=[]
    for b in [64,128,256]:
        for _ in range(15):one(b)
        t=tick()
        for _ in range(100):one(b)
        dt=tick()-t
        perf.append((b,100/dt,100*b/dt))
    net.eval()
    speed={}
    for b in [64,256,512]:
        q,s,c=zip(*rows[:b])
        net.generate(q,s)
        t=tick()
        for _ in range(12):net.generate(q,s)
        speed[b]=12*b/(tick()-t)
    t=tick()
    for q,w,y in v:
        assert run(expert(Question(*q),w[3]),w).answer==y
    vm=len(v)/(tick()-t)
    result=dict(rows=len(v),train=perf,infer=speed,vm=vm,device=torch.cuda.get_device_name(0),params=sum(p.numel()for p in net.parameters()),peak=torch.cuda.max_memory_allocated(),health=safety())
    print(result)
    put('bench.json',result)
if __name__=='__main__':
    with job('pilot'):main()
