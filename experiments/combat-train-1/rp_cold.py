"""Read-only reconstruction of selection, with cold, independent forward passes."""
from pools import *
def main():
    guard();setup()
    p=read(LOCK);verify_code(p['code'])
    training=read(R/'trained.json');assert training['plan']==pin(LOCK)
    d=Data();n=p['level']['updates'];pts=p['points']
    sub={k:[] for k in NAMES}
    for ref in training['all']:
        z=read(open_pin(ref));sub[z['name']].append(z)
    rooms=d.dev_tiers
    masks=[rooms==d.v.number('group',g) for g in TIERS]
    truth=d.all['y'][d.dev].astype('f8')
    def recalc(y):
        assert y.shape==(28024,)
        return float(np.sqrt(sum(np.dot(y[m]-truth[m],y[m]-truth[m])/m.sum() for m in masks)/2))
    chosen={};curves=[];channels=[]
    for name,chain in sub.items():
        guard();width=name.split('-')[1]
        assert [v['stop'] for v in chain]==list(range(256,n+1,256))
        assert [v['stop'] for v in chain if v['dev'] is not None]==pts
        assert chain[0]['source']==p['initial'][width]
        for a,b in zip(chain,chain[1:]):
            assert a['after']==b['before'] and a['ckpt']==b['source']
        measured={}
        for z in chain:
            if z['dev'] is None:continue
            with np.load(open_pin(z['evidence'])) as record:
                score=recalc(record['dev'])
            assert abs(score-z['dev']['balanced'])<1e-10
            measured[z['stop']]=score
            curves.append(dict(name=name,step=z['stop'],balanced=score,
                **{g+'_'+k:z['dev'][g][k] for g in TIERS for k in ('rmse','bias','death')}))
        step=min(measured,key=lambda v:(measured[v],v))
        best=chain[step//256-1]
        for point in sorted({step,n}):
            z=chain[point//256-1];x=load_torch(z['ckpt'])
            assert x['plan']==pin(LOCK) and x['step']==point and x['name']==name
            assert all(a['step'].item()==point for a in x['opt']['state'].values())
            m=wide.architecture(width)
            m.load_state_dict(x['weights'],strict=True)
            assert tensors(m)==x['hash']==z['after']
            # Original scatter implementation on CPU, without incidence or global tables.
            local=np.arange(0,len(truth),113)
            ids=d.ids[d.dev[local]]
            args,_=d.v.torch_batch(ids)
            with torch.no_grad():cpu=d.all['h'][d.dev[local]]-m(*args).numpy()
            m=efficient(m.cuda())
            again,metric=predict(d,m)
            with np.load(open_pin(z['evidence'])) as f:assert np.array_equal(f['dev'],again)
            err=cpu-again[local]
            assert abs(err).max()<=.001 and np.mean(err**2)**.5<=.0001
            gap=spread(m)
            assert gap==z['spread']
            channels.append(dict(model=name,step=point,cpu_max=abs(err).max(),cpu_rms=np.mean(err**2)**.5,
                      selection=step==point,final=point==n,spread=gap,hash=z['after']))
        chosen[name]=dict(step=step,ckpt=best['ckpt'],hash=best['after'],score=measured[step],last=chain[-1]['ckpt'],
                          final=measured[n],gap=measured[n]-measured[step],pred=best['evidence'])
        print(name,step,round(measured[step],5),flush=True)
    assert len({c['hash'] for c in chosen.values()})==12
    end=dict(trained=pin(R/'trained.json'),selection=chosen,cold=channels)
    table('curves.csv',curves);table('cold.csv',channels)
    emit('choices.json',end)
    print(stable(R/'cold.json',end),flush=True)
if __name__=='__main__':main()
