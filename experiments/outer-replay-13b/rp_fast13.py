"""Engineering only. Compare to the saved eager pilot for the identical 640 steps."""
from rp_fit13 import *
from replaygraph13 import Replay
def run():
    device=init_device()
    assert device=='cuda'
    test_math()
    lock=fast(files('PN'));b=fast(done('PN'));rs=[]
    for q,v,h in zip(lock['questions'],b['audit'],b['refs'],strict=True):
        if 'partial' in v:continue
        a=fast(open_pin(h));assert a['t']['id']==q['id'] and len(a['rows'])==4
        rs.append(dict(q=q,y=[k['net'] for k in a['rows']],source='pilot'))
    data=pack13(rs,device)
    torch.manual_seed(91061)
    net=load(91061).to(device)
    opt=optimizer(net)
    draws=torch.tensor(stream(len(rs),640,120161),device=device)
    replay=Replay(net,opt,data)
    torch.cuda.synchronize()
    intervals=[]
    for j,k in [(0,64),(64,352),(352,640)]:
        tick=time.perf_counter()
        for v in range(j,k):stat=replay(draws[v],v)
        assert torch.isfinite(stat).all()
        torch.cuda.synchronize()
        intervals.append((time.perf_counter()-tick)/(k-j))
    m=read(JOB/'pilot-gpu.json')
    weights=torch.load(open_pin(m['model']),map_location='cpu',weights_only=True)
    errors={k:float((v.cpu()-weights[k]).abs().max()) for k,v in net.state_dict().items() if not torch.equal(v.cpu(),weights[k])}
    print('seconds',intervals,'different tensors',len(errors),'max error',max(errors.values(),default=0),flush=True)
    assert not errors and fingerprint9(net)==m['hash']
    put5(JOB/'pilot-replay.json',dict(tensors=len(weights),peak=torch.cuda.max_memory_allocated(),seconds_per_step=intervals,
        steps=640,eager=pin(JOB/'pilot-gpu.json'),hash=fingerprint9(net)))
if __name__=='__main__':run()
