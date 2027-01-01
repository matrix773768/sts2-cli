"""Time pure quotes on a common sequence of exact stored public C batches."""
from runtime12 import *
from measures12 import stats
def run():
    guard()
    init(['F11KB','B12'])
    dec=Counter();frames=[]
    for path in sorted((old.W/'test').glob('*')):
        sample=read(path)
        for job,msg in sample['old']:
            if job['depth']==0:continue
            bs=[r['bound']for col in msg['columns']for r in col if not r.get('error')and r['hp'] is None]
            if bs:frames.append((bs,msg['deck'],job['depth']))
    assert frames
    clock=defaultdict(list);log=[]
    r,warm=read(W/'panels/pilot.gz')[0]
    with closing(connect())as host:
        # Initialize the original deployment and verify its normal executable
        # identity. This run is excluded from every quote measurement.
        play(host,warm,'Plan')
        class Original:
            def __init__(self):
                self.lane=host.engine.lanes[host.live.W]
                self.lane.clock=Counter()
            def reset(self):pass
            def prices(self,bs,d,depth):return self.lane.score(dict(c_menu=[dict(end=b)for b in bs],deck=d))[1]
        engines=dict(original=Original(),F11KB=a.engines['F11KB'],B12=a.engines['KB'])
        for step in range(11):
            for which in list(engines)[::1-2*(step%2)]:
                obj=engines[which]
                for bs,deck,depth in frames:
                    def stamp(mode,items):
                        if mode!='hot':obj.reset()
                        t=time.perf_counter_ns()
                        y=np.asarray(obj.prices(items,deck,depth),float)
                        if step:clock[which+'_'+mode].append((time.perf_counter_ns()-t)/len(items)*1.e-3)
                        return y
                    y=stamp('cold',bs);cached=stamp('hot',bs);mix=stamp('mixed',bs+bs)
                    rev=stamp('reverse',bs[::-1])[::-1]
                    err=max(np.max(abs(y-cached)),np.max(abs(y-rev)),np.max(abs(np.r_[y,y]-mix)))
                    assert err<=.0002,(which,err)
                    if not step:
                        solo=[stamp('one',[b])[0]for b in bs]
                        assert np.max(abs(y-solo))<.0002
                        log.append(dict(model=which,depth=depth,batch=len(bs),unique=len(set(map(hashboard,bs))),order=err,solo=float(np.max(abs(y-solo))),y=y))
        assert not host.identity()['denied']
    print('pure',len(frames),{k:np.round(stats(v),2).tolist()for k,v in clock.items()if k.endswith(('cold','hot'))})
    save(W/'review/pure.gz',dict(timing=clock,log=log,unit='microseconds per requested C, ten bidirectional passes, warmup excluded'))
if __name__=='__main__':run()
