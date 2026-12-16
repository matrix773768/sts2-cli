"""One CPU inference run before any confirmation rollouts. No fighting in this job."""
from rp_train7 import *
from inference7 import predict_table,from_archive,speed
def choose():
    gate(500000000)
    torch.set_num_threads(1)
    assert not CHOICES.exists() and all(not (DATA/name).exists() for name in TEST)
    obj=fast(WEIGHTS)
    root=CACHE/'portable'
    root.mkdir(exist_ok=True)
    nets={a:restored(a,obj['best'][a]['weights'],'cpu') for a in ARMS}
    x={a+'/'+k:v.detach().numpy() for a,net in nets.items() for k,v in net.state_dict().items()}
    tmp=root/'staged.npz'
    dst=root/'models.npz'
    if not dst.exists():
        with tmp.open('xb') as f:
            np.savez_compressed(f,**x)
        tmp.rename(dst)
    reloaded={a:from_archive(a,root) for a in ARMS}
    for a,net in nets.items():
        for k,v in net.state_dict().items():
            assert torch.equal(v,reloaded[a].state_dict()[k])
    atlas=obj['meta']['atlas']
    sources={u['id']:u for u in list_problems(['held','late'])}
    tasks=[t for name in TEST for t in items(name)]
    tic=perf_counter()
    table=predict_table(reloaded,tasks,sources,atlas)
    seconds=perf_counter()-tic
    state=inputs(assemble(sources[tasks[0]['id']],tasks[0]['moves'][0]),'full')
    rates=speed(nets['progress'],state,atlas)
    assert all(not (DATA/name).exists() for name in TEST)
    assert len(table)==len(tasks) and all(len(t['moves'])==4 for t in tasks)
    pairs={(r['t']['id'],r['t']['enemy']):r for r in table if r['t']['group']=='confirm'}
    for r in table:
        if r['t']['group']=='confirm2':
            ref=pairs[(r['t']['id'],r['t']['enemy'])]
            assert r['choice']==ref['choice']
    print(put5(CHOICES,dict(at=now().isoformat(),weights=pin(WEIGHTS),frozen=pin(FROZEN),
        arrays=pin(dst),registry=sig(atlas),sources={k:sig(v) for k,v in sources.items()},
        rows=table,seconds=seconds,speed=rates,unmeasured=True)))
    print(len(table),seconds,rates)
if __name__=='__main__':
    choose()
