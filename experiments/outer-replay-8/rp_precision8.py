"""Separate training-device checkpoint selection from portable, CPU-locked choices."""
from rp_train8 import *
from metrics7 import write_csv

def metrics():
    setup()
    meta=fast(FROZEN)['meta']
    fit=fast(FIT)
    tr=fast(FROZEN)['data']['dev']
    db=fast(OUT/'problems.json.gz')
    rows=[]
    report={}
    for device in ('cpu','cuda'):
        nets=load_models(CACHE/'models.npz',device)
        dev=build_data(db,tr,meta['atlas'],device,False)
        for a,n in nets.items():
            m=devscore(n,a,dev,tr,meta['scale'])
            print(device,a,m,fit['best'][a]['dev'],flush=True)
            rows.append(dict(device=device,arm=a,**m))
            high=a in HIGH_ARMS
            report[device,a]=infer(a,n,dev[0][high],meta['scale'])[dev[1][high].cpu().numpy(),0]
    differences=[]
    for a in ARMS:
        x,y=[report[k,a] for k in ('cpu','cuda')]
        print(a,np.abs(x-y).max(),flush=True)
        start=0
        for b in tr:
            t=b['t']
            end=start+len(b['N'])
            if len(t['moves'][0])==1:
                p,q=[z[start:end:t['n']] for z in (x,y)]
                if p.argmin()!=q.argmin():
                    differences.append(dict(arm=a,id=t['id'],enemy=t['enemy'],cpu=p.tolist(),cuda=q.tolist(),length=len(p)))
            start=end
    print('changes',len(differences),str(differences)[:430],flush=True)
    for r in rows:
        if r['device']=='cuda':
            assert all(r[k]==v for k,v in fit['best'][r['arm']]['dev'].items())
    write_csv(OUT/'precision.csv',rows)
    if differences:
        write_csv(OUT/'dev_precision.csv',differences)
if __name__=='__main__':metrics()
