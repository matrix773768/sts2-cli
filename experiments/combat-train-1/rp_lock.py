"""Select the largest admissible registered design strictly by duration and space."""
from net import *
def main():
    guard();setup()
    gate=read(R/'pilot/gate.json')
    full=read(open_pin(gate['pilot']))
    pilot=read(open_pin(full['plan']))['pilot']
    gpu=read(open_pin(pilot));arms=gpu['runs']
    donor=R/'pilot/parents.json.gz';parents=obj(donor)
    assert set(arms)==set(ARMS) and len(full['raw'])==32 and len(parents['parents'])==64
    assert all(t['flips']==[] for t in gate['details']) and len(gpu['batches'])==24
    assert full['workers']==8 and parents['workers']==6
    assert read(R/'orders.json')['loader']==sha(PREV/'dataset.py')
    for w,x in gpu['initial'].items():
        m,_=init(w);assert tensors(m)==load_torch(x)['hash']
    opts=[];choice=None;space=free()
    # One startup per stage. Charge the slower steady rate across the two halves
    # of the measured donor tail and of the 13-version pilot. No time overlap credit.
    donor_rate=max((39.99-26.31)/31,(parents['time']-39.99)/32)
    z=full['splits']
    real_rate=max((z['16']-z['8'])/8,(full['seconds']-z['16'])/16)
    for level,n,count,m in [('L+',32768,2048,512),('L',32768,1024,256),('M+',16384,2048,512),
                     ('M',16384,1024,256),('S',8192,512,128),('floor',4096,256,64)]:
        fit=3*sum((a['target']+a['update']+a['save']+.035)*n/256+a['dev']*len(points(n)) for a in arms.values())
        cold=3*sum(a['cold']*2 for a in arms.values())
        costs=dict(training=fit,cold=cold,acquire=27+donor_rate*count,
                   full=z['8']+real_rate*m*2,setup_and_locks=100)
        seconds=sum(costs.values())*1.2
        storage=int(n/256*12*7000000+count*2400000+2*m*max(gate['sizes'])*2+2000000000)
        option=dict(level=level,updates=n,donors=count,per=m,seconds=seconds,bytes=storage,cost=costs)
        opts.append(option)
        if choice is None and seconds<remain()-1200-30 and space-storage>105000000000:choice=option
    print(opts[:2],remain(),flush=True)
    assert choice is not None
    n=choice['updates'];orders=read(R/'orders.json')['refs']
    ids={};cover={}
    with np.load(R/'maps.npz') as data:
        local=data['local'];f=data['battle']
    v=Dataset(verify=True)
    for s,p in orders.items():
        with np.load(open_pin(p)) as raw:ids[s]=raw['ids'][:n]
        g=ids[s]
        b=v.points[g]['battle'];assert local[g].min()>=0 and local[g].max()<246377
        assert all(np.all(v.fights[b[:,i*80:i*80+80]]['group']==v.number('group',k)) for i,k in enumerate(TIERS))
        cover[s]=dict(rows=len(np.unique(g)),battles=len(np.unique(b)),families=len(np.unique(v.fights[np.unique(b)]['seed'])),
                      groups=[len(np.unique(g[:,i*80:i*80+80])) for i in (0,1)],digest=digest(g))
    seq=put_np(R/'sequence.npz',**ids,lr=schedule(n))
    assert remain()>1200+choice['seconds']
    doc=dict(clock=META,locked=stamp(),level=choice,candidates=opts,security=1.2,overlap_credit=0,
        cutoff=CUT.isoformat(),floor=100000000000,stop=105000000000,code=code(),
        prep=pin(R/'inputs.json'),verification=pin(R/'raw-proof.json'),source=pin(RELEASE),native=pin(R/'pilot/gate.json'),
        gpu=pilot,calibration=pin(donor),registry=pin(REG),initial=gpu['initial'],seeds=SEEDS,arms=ARMS,
        sampler=pin(R/'orders.json'),sequence=seq,coverage=cover,points=points(n),numpy=np.__version__,
        torch=str(torch.__version__),target='P0 Y, H-Y or H-G(lambda=.7, frozen 256), gamma 1',
        schedule='MSE/64, FP32 AdamW fused wd=.01 clip10 .00035 constant then cosine x.1, no EMA',
        select='min(balanced positive dev RMSE,step), identical 12 trajectories',
        natural='first donors in confirmation. 6 workers. P0 FULL both tiers, no domain reuse, no replacement',
        assign='arena.allocate: SHA256 compact JSON UTF8 [CT1-root-v1,room,seed] then add start within seed, tie by seed or start and j',
        order='SHA256 compact JSON UTF8 [CT1-order-v1,seed,room,start,version], tie by version. 8 workers.',
        primary='common complete 13, Y TD-MC mean over width and seeds, rooms equal, no conditioning on wins',
        infer='ascending ancestors, PCG64(26121890) int64 indices with replacement 20000 times, room reweight each time, linear .025/.975',
        secondary='width, interaction, per seed and leave one out, rooms, vs P0, HP and outcomes, active potions, fairy, lizard, cost',
        limitations='no confirmation on floor or shortfalls or consequential missingness. conditional on 12 weights.')
    print(put(LOCK,doc),choice['level'],flush=True)
if __name__=='__main__':main()
