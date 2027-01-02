from base13 import *
from cache13 import batches
from net13 import Model,torch
from features13 import Frame,NAMES
import numpy as np
def trial():
    guard(32000000);t=time.perf_counter()
    rows=list(batches('pilot'));print('loaded',time.perf_counter()-t)
    q=Frame([x[-2]for x in rows],True);y=torch.tensor([x[-1] for x in rows],dtype=torch.float32)
    stats={};run=[];npgen=np.random.default_rng(13)
    for c in CELLS:
        ix=[i for i,row in enumerate(rows)if row[0]==c]
        stats[c]=dict(reasons=Counter(q.reasons[i]for i in ix),
            windows=dict(zip(NAMES,q.tab['w'][ix,...,0].max(1).sum(0).astype(int).tolist())))
        print(c,stats[c]['reasons']['ok'],stats[c]['windows'])
    for threads in [1,3,5]:
        torch.set_num_threads(threads);torch.manual_seed(12)
        m=Model();opt=torch.optim.AdamW(m.parameters(),lr=.0018,foreach=True)
        ns=sum(p.numel()for p in m.parameters())
        for k in [16,4,1]:
            dt=Counter()
            for j in range(32):
                ix=npgen.choice(len(rows),128,False)
                a=time.perf_counter();inp=q.args(ix,k,npgen);b=time.perf_counter()
                opt.zero_grad(set_to_none=True)
                u,v=m(inp,marginal=j%2==1)
                l=((u-y[ix]).square()+(v-y[ix]).square()).mean()/2
                assert torch.isfinite(l)
                d=time.perf_counter();l.backward();opt.step()
                if j>3:dt.update(pack=b-a,net=d-b,update=time.perf_counter()-d)
            dt={name:v/28 for name,v in dt.items()}
            print(threads,k,ns,dt,'per_s',128/sum(dt.values()),'mse',float(l.detach()),flush=True)
            run.append([threads,k,dt])
    torch.set_num_threads(1);m.eval();speed=[]
    with torch.inference_mode():
        for n in [1,8,32,128]:
            times=[]
            for j in range(16):
                ix=npgen.choice(len(rows),n,False)
                a=time.perf_counter();src=Frame([rows[i][-2]for i in ix],True)
                b=time.perf_counter();inp=src.args(list(range(n)),16,domain=13007);c=time.perf_counter()
                u,v=m(inp);end=time.perf_counter()
                times.append([(b-a)/n,(c-b)/n,(end-c)/n])
            speed.append([n,np.median(times,0).tolist()])
    print(speed,private_bytes(),stamp())
    freeze('pilot',costs=run,rates=speed,resources=private_bytes(),stats=stats,parameters=ns,
        code=code('features13.py','deal13.py','net13.py','pilot13.py'))
