from bind import *
INPUTS=('EVAL-LOCK.md','CANDIDATES.md','plan.json','fit.py','flat.py','common.py','api.py','lab.py','factor.py','induce.py','memory.py','sparse.py','assoc.py','bind.py','fit_bind.py','adapt.py')
def go():
    p=check()
    assert not Path('freeze.json').exists()
    x={'plan':fh('plan.json'),'files':{k:fh(k)for k in INPUTS},'reference':'flat','primary':'bind','additional':'bind96','cap':[0,32],'flat_adapt':'mild','steps':p['steps'],'seeds':p['seeds']}
    put('candidate-lock.json',x)
    z=training()
    for seed in x['seeds']:
        for cap in x['cap']:
            start=time.time()
            for step in x['steps']:
                f=file(seed,step,cap)
                if f.exists():continue
                m=fitone(z,seed,step,cap)
                store_one(seed,step,cap,m)
                tick=dict(seed=seed,cap=cap,step=step,elapsed=m['elapsed'],machine=safety(),sha=fh(f))
                with open(D/'bind/timing.jsonl','ab')as h:h.write(raw(tick)+b'\n')
            print('built',seed,cap,round(time.time()-start,3),flush=True)
if __name__=='__main__':
    with job('bind-confirm'):go()
