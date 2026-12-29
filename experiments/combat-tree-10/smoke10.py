"""Two DEV entries, both routes, public controller API only."""
from controller10 import controller,live
from local10 import OUT,closing,time,save,info,get
if __name__=='__main__':
    loc=OUT/'smoke'/str(time.time_ns())
    positions=live.cohort('dev',192)
    with closing(live.pv.g.Probe('g3'))as reader,controller(loc) as play:
        from types import SimpleNamespace
        stats=[]
        for cell in ('1Weak','2Boss'):
            r=live.p.development(SimpleNamespace(probe=reader),positions[cell][0])
            x=play(r);y=get(f'dev/confirm/{cell}-0.gz')['result']
            assert all(x[k]==y[k]for k in ('won','tape','projection','settled','fees','backend'))
            stats.append(x['backend'])
        assert stats==['v30','native']
        info('reuse',save('smoke.json',dict(test=stats)))
