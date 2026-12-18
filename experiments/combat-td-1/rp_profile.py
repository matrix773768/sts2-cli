"""Historic learning diagnostics. No new simulations or fit decisions."""
from night import *
T=JOB/'training'
ARMS=('P0','P1-MC','P1-TD')
def report():
    gate(late=True)
    with np.load(T/'baseline.npz') as z:
        meta,nxt,dist,train,dev,base=[z[k] for k in ('meta','nxt','dist','train','dev','vdev')]
    choice=read(T/'cold.json')
    roles={'P0':base};curves=[];changes=[]
    for name in ARMS[1:]:
        v=choice['models'][name]
        item=read(open_pin(v['selection']))
        with np.load(open_pin(item['best']['values'])) as z:roles[name]=z['values']
        for ref in item['rows']:
            d=read(open_pin(ref))
            curves.append(dict(policy=name,step=d['step'],rmse=d['dev']['balanced_RMSE'],
                   elite=d['dev']['Elite']['RMSE'],boss=d['dev']['Boss']['RMSE'],clipped=d['clipped'],
                   scaled_loss=d['scaled_loss'],different=d['different'],wall=d['wall'],peak_bytes=d['peak'],
                   best=int(d['step']==v['step']),checkpoint=d['ckpt']['sha256']))
            if name=='P1-TD':
                with np.load(open_pin(d['block'])) as z:
                    loss,w=z['loss'],z['w']
                delta=loss-(meta[train,4]-meta[train,5])
                assert np.all(delta[dist[train]==0]==0) and np.count_nonzero(delta)==d['different']
                for lo,hi,part in ((1,1,'1'),(2,3,'2-3'),(4,6,'4-6'),(7,10000,'7+'),(1,10000,'all')):
                    sel=(dist[train]+1>=lo)&(dist[train]+1<=hi)
                    changes.append(dict(block=d['step']//256,start=d['step']-256,remaining=part,C=int(sel.sum()),
                        changed=int(np.count_nonzero(delta[sel])),bootstrap=int((dist[train][sel]>0).sum()),
                        mean_abs=float(np.abs(delta[sel]).mean()),frozen_negative=int((w[sel]<0).sum()),
                        frozen_above_entry=int((w[sel]>meta[train,4][sel]).sum())))
    bands=[]
    for t,room in enumerate([*TIERS,'all']):
        for lo,hi,part in ((1,1,'1'),(2,3,'2-3'),(4,6,'4-6'),(7,10000,'7+'),(1,10000,'all')):
            sel=(dist[dev]+1>=lo)&(dist[dev]+1<=hi)
            if t<2:sel&=meta[dev,3]==t
            for role,y in roles.items():
                err=y[sel]-meta[dev[sel],5]
                bands.append(dict(room=room,remaining=part,policy=role,C=len(err),RMSE=np.sqrt(np.mean(err**2)),
                                  bias=err.mean(),mae=np.abs(err).mean(),truth=meta[dev[sel],5].mean()))
    buckets=defaultdict(list)
    for ref in read(JOB/'data/bound.json')['parts']:
        for f in obj(open_pin(ref))['battles']:buckets[f['split'],f['room']].append(f)
    stats=[]
    for (sp,k),fs in sorted(buckets.items()):
        n=sum(len(f['rows']) for f in fs)
        stats.append(dict(partition=sp,room=k,families=len({v['seed'] for v in fs}),fights=len(fs),C=n,
                     distinct_features=len({r[2] for v in fs for r in v['rows']}),wins=sum(f['win'] for f in fs),
                     negative=sum(r[1]<f['Y'] for f in fs for r in f['rows']),without_C=sum(not f['rows'] for f in fs),
                     steps_boot=sum(max(0,len(f['rows'])-1) for f in fs),single=sum(len(f['rows'])==1 for f in fs),
                     length_2_3=sum(2<=len(f['rows'])<=3 for f in fs),length_4_6=sum(4<=len(f['rows'])<=6 for f in fs),
                     length_7plus=sum(7<=len(f['rows']) for f in fs)))
    table('historical.csv',stats);table('train.csv',curves);table('target-coverage.csv',changes);table('dev.csv',bands)
    emit('training.json',dict(cold=choice,lock=read(T/'lock.json'),baseline=pin(T/'baseline.npz'),
                            target=pin(T/'chains.json.gz'),revision=read(JOB/'amendment.json')))
    print(changes[4],changes[-1])
if __name__=='__main__':report()
