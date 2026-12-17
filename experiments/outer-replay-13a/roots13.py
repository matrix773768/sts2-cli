"""Per-world evidence for cases, and split-key decisions on RP12. No grouping on observed advantage."""
from statistics13a import *
def main():
    with gzip.open(OUT/'root_metrics.csv.gz','rt',encoding='utf-8',newline='') as handle:
        src=defaultdict(dict)
        for r in csv.DictReader(handle):
            if r['panel']=='12':src[int(r['seed']),r['model']][r['bucket'],r['target']]=r
    by_root=[];diag=[]
    meta=read(OUT/'inputs12.json.gz')
    z=load(OUT/'observed12.npz')
    for i,r in enumerate(meta):
        s=r['seed']
        key=dict(seed=s,act=r['act'],floor=r['floor'],enemies=r['enemies'],size=r['size'],cap=r['cap'])
        for arm in ARMS:
            d=src[s,arm]
            def avg(b,f):
                return np.mean([float(d[b,j][f]) for j in ['elite','boss']])
            base=dict(key,model=arm)
            for b in ['all','d1','d2','d3','edit1','edit2','edit3','fixed_size']:
                for f in ['rank','repeat','hp','signal','gap_mse']:base[b+'_'+f]=avg(b,f)
            for f in ['mse','common','local','x_hp','all_die','death']:base[f]=avg('paths',f)
            for f in ['M','G','X']:base[f+'_gain']=avg(f,'vs_V7')
            by_root.append(base)
        y=z['loss'][i].mean(-1)
        cv=choose(np.pad(y[:,::-1],((0,0),(0,0),(20,0))))
        q=dict(seed=s,uniform=y.mean(),history=y[:,:,r['history']].mean())
        for m in ['M','X']:
            q[m+'8']=np.take_along_axis(y,cv[m][...,None],axis=-1).mean()
        diag.append(q)
    table('cases.csv',by_root)
    table('crossfit.csv',sorted(diag,key=lambda r:r['seed']))
    ordered=sorted(diag,key=lambda r:r['seed'])
    comp=[]
    for m,k in [('M8','uniform'),('X8','uniform'),('M8','X8'),('M8','history'),('X8','history')]:
        x=np.array([r[k]-r[m] for r in ordered])
        lo,hi=interval(weights(len(x))@x)
        comp.append(dict(method=m,control=k,hp=x.mean(),lo=lo,hi=hi))
    table('crossfit_summary.csv',comp)
if __name__=='__main__':main()
