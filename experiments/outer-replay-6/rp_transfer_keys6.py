"""Post hoc 16-key sensitivity at every actually reached entrance. Never count this as natural."""
from domain6 import *
from rp_assay6 import worker,put5,FIX,gate,ProcessPoolExecutor
from rp_chain import execute,point
from rp_transfer6 import TRANSFER

PANEL=TRANSFER/'keys.json.gz'

def task(z):
    seed,ref,k=z
    gate(350000000)
    r=read(open_pin(ref))
    v=r['full']
    assert v['verified'] and v['seed']==seed
    h=TRANSFER/'sensitivity'/str(seed)/r['summary']['arm']
    p=h/(str(k)+'.json.gz')
    if not p.exists():
        out=execute(worker('stage2'),ref,FIX,'rp6/transfer-post',k,h/('proof-'+str(time.time_ns())),data=v)
        put5(p,out)
    row=read(p)
    assert row['origin']==ref and row['index']==k
    return pin(p)

def run(workers):
    if not PANEL.exists():
        panel=[]
        seen={}
        for ref in read(TRANSFER/'complete.json')['records']:
            r=read(open_pin(ref))
            t=r['summary']
            q=t['seed']
            if not t['bouts']:
                panel.append(dict(seed=q,arm=t['arm'],ref=ref,source=None))
                continue
            w=r['full']['world']
            p=point(w)
            key=sig([q,w['tape'][:p['step']+1],p['ov_pre'],p['rp_rng']])
            src=seen.setdefault(key,ref)
            panel.append(dict(seed=q,arm=t['arm'],ref=ref,source=src,entry=key))
        put5(PANEL,dict(panel=panel,at=now().isoformat(),posthoc=True,n=16,base=pin(TRANSFER/'complete.json')))
    cfg=read(PANEL)
    unique={r['entry']:r for r in cfg['panel'] if r['source']}
    jobs=[(r['seed'],r['source'],k) for k in range(cfg['n']) for r in unique.values()]
    with ProcessPoolExecutor(workers) as pool:
        refs=[]
        for i,ref in enumerate(pool.map(task,jobs),1):
            refs.append(ref)
            if i%16==0:
                print(i,len(jobs),flush=True)
    print(put5(TRANSFER/'sensitivity.json.gz',dict(records=refs,plan=pin(PANEL))))

if __name__=='__main__':
    run(int(sys.argv[1]))
