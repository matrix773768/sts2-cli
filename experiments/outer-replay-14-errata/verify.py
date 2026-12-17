"""Independent native-layout NumPy check of corrected values, actions and all old control rows."""
import argparse
import csv
import gzip
import hashlib
import json
from functools import lru_cache
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent
DST = ROOT/'results'
P = ROOT.with_name('outer-replay-14')/'results'
A = ROOT.with_name('outer-replay-13a')/'results'
B = ROOT.with_name('outer-replay-13b')/'results'

def rows(path):
    with path.open(encoding='utf8',newline='') as f:return list(csv.DictReader(f))

def close(x,y):
    np.testing.assert_allclose(np.asarray(x,float),np.asarray(y,float),atol=1e-9,rtol=0)

@lru_cache(None)
def draws(n):
    return np.random.default_rng(140014).choice(n,size=(10000,n))

def ci(v):
    return [v.mean(),*np.percentile(v[draws(len(v))].mean(1),[2.5,97.5])]

def select(f):
    # Stable sort independent of the argmin implementation. f: seed, world, enemy, node.
    best=np.argsort(f[...,20:],kind='stable',axis=-1)[...,0]
    path=np.zeros(best.shape,dtype=int)
    for base in (0,4,20):
        positions=base+4*path[...,None]+np.arange(4)
        level=np.take_along_axis(f,positions,-1)
        path=4*path+np.argsort(level,kind='stable',axis=-1)[...,0]
    return best,path

def direct(f,one,two):
    # Each fold enters independently as world x enemy x path. The fourth row is the ensemble.
    z=np.concatenate([f,f.mean(0,keepdims=True)],0)
    p=z[...,20:]
    x,g=select(z)
    mid=(one+two)*.5
    h=(one-two)*.5
    residual=p-mid
    pick=lambda y,i:np.take_along_axis(y[None],i[...,None],-1)[...,0]
    ordinary=dict(mse=(residual**2-h**2).mean(-1),common=residual.mean(-1)**2-h.mean(-1)**2,
        local=residual.var(-1)-h.var(-1),bias=residual.mean(-1),
        foldA=np.mean((p-one)**2,-1),foldB=np.mean((p-two)**2,-1),
        x=pick(mid,x),xA=pick(one,x),xB=pick(two,x),span=np.ptp(p,axis=-1),
        gap=np.diff(np.sort(p,axis=-1)[...,:2],axis=-1)[...,0],g=pick(mid,g),gx_same=x==g,
        top4=np.take_along_axis(mid[None],np.argsort(p,kind='stable',axis=-1)[...,:4],-1).mean(-1))
    ordinary['x_over_g']=ordinary['g']-ordinary['x']
    ordinary['saving']=mid.mean(-1)-ordinary['x']
    i,j=np.tril_indices(64,-1)
    def diff(a):return a[...,i]-a[...,j]
    def rank(r):return ((r>0)+.5*(r==0)).mean(-1)
    ordinary['rank']=rank(diff(p)*diff(mid))
    vectors={k:v[:3].mean((0,2)) for k,v in ordinary.items()}
    vectors.update({'ensemble_'+k:v[3].mean(-1) for k,v in ordinary.items()})
    pair=p[[0,1,0]]-p[[1,2,2]]
    vectors.update(uniform=mid.mean((1,2)),repeat=rank(diff(one)*diff(two)).mean(1),
        non_tie=(diff(mid)!=0).mean((1,2)),actual_span=np.ptp(mid,axis=-1).mean(-1),
        spread=(pair**2).mean((2,3)).sum(0)/9,spread_common=(pair.mean(-1)**2).mean(-1).sum(0)/9,
        spread_local=pair.var(-1).mean(-1).sum(0)/9,
        seed_switch=(x[[0,1,0]]!=x[[1,2,2]]).mean((0,2)))
    payments=np.stack([ordinary['xA'],ordinary['xB'],pick(one,g),pick(two,g),x==g],-1)
    first=x[:3]//16!=g[:3]//16
    later=(x[:3]//16==g[:3]//16)&(x[:3]//4!=g[:3]//4)
    gain=ordinary['x_over_g'][:3]
    extra=dict(first_change_share=first.mean((0,2)),second_only_share=later.mean((0,2)),
               gain_first=(first*gain).mean((0,2)),gain_second=(later*gain).mean((0,2)))
    close(extra['gain_first']+extra['gain_second'],vectors['x_over_g'])
    return vectors,payments,np.stack((x[:3],g[:3]),-1),extra

def collect(path,one,two):
    with np.load(path) as data:
        pred,actions=data['pred'],data['action']
        if path.parent==P and path.name=='transfer.npz':
            pred,actions=pred[:,-1],actions[:,-1]
    out={}
    for pool,base in [('half',6),('full',0)]:
        for i,k in enumerate('ABCD'):
            key=(slice(base+i%2,base+6,2),i//2)
            result=direct(pred[key].astype(float),one,two)
            np.testing.assert_array_equal(result[2],actions[key])
            out[pool+'/'+k]=result
    return out

def table(name):
    target='transfer' if name.startswith('lookback') else 'RP12'
    old,new=[rows(root/(name+'.csv')) for root in (P,DST)]
    assert len(old)==len(new)
    affected=[]
    for a,b in zip(old,new,strict=True):
        if a['panel']!=target:assert a==b
        else:
            for k in ('model','mode','effect','panel','world','worlds','times','left','right'):
                if k in a:assert b[k]==a[k]
            affected.append(b)
    return affected

def check_tables(v,world):
    levels=table('lookback')
    assert len(levels)==8
    for r in levels:
        expected={k:t.mean() for k,t in v[r['model']][0].items()}
        for k in ('','ensemble_'):
            a=expected[k+'mse']
            if a>=0:expected[k+'rmse']=np.sqrt(a)
            else:assert not r[k+'rmse']
        assert set(expected)=={k for k,val in r.items() if val}-{'model','panel','worlds','times'}
        close([r[k] for k in expected],list(expected.values()))
    paired=table('lookback_paired')
    assert len(paired)==14
    for r in paired:
        a,b=[v[r[k]][0] for k in ('left','right')]
        for key in ('mse','common','local','x','ensemble_mse','spread'):
            close([r[key+t] for t in ('','_lo','_hi')],ci(a[key]-b[key]))
    for pool in ('full','half'):
        detail,margins=[table('search_'+k) if pool=='full' else rows(DST/('half_'+k+'.csv'))
                        for k in ('worlds','margins')]
        assert (len(detail),len(margins))==(128,14)
        patterns={}
        for mode,ix in [('single',slice(3)),('ensemble',slice(3,4))]:
            for arm in 'ABCD':
                raw=v[pool+'/'+arm][1][ix].mean((0,2))
                d=[r for r in detail if r['mode']==mode and r['model']==arm]
                np.testing.assert_array_equal([int(r['world']) for r in d],world)
                close([[r[k] for k in ('x1','x2','g1','g2','same')] for r in d],raw)
                patterns[arm]=raw[:,2:4]-raw[:,:2]
                close([r['saving'] for r in d],patterns[arm].mean(1))
                patterns[arm+'_G_minus_X']=patterns[arm]
                patterns[arm+'_x']=raw[:,:2]
                patterns[arm+'_g']=raw[:,2:4]
            patterns['A_minus_D_at_X']=patterns['A_x']-patterns['D_x']
            patterns['A_minus_D_at_G']=patterns['A_g']-patterns['D_g']
            patterns['D_search_margin_change']=patterns['D']-patterns['A']
            for r in margins:
                if r['mode']!=mode:continue
                folds=patterns[r['effect']]
                a=folds.mean(1)
                close([r[k] for k in ('mean','lo','hi','first','second')],[*ci(a),*folds.mean(0)])
                close([r[k] for k in ('positive','negative','ties','largest','largest_gain','two_largest_sum','loo_min','loo_max')],
                      [sum(a>0),sum(a<0),sum(a==0),world[a.argmax()],a.max(),np.sort(a)[-2:].sum(),
                       (a.sum()-a.max())/15,(a.sum()-a.min())/15])
    print('OK corrected tables, two folds, both pools and ensembles, 220 unaffected rows')

def readout(result):
    v,_,_,extra=result
    return dict(mse=v['mse'],local=v['local'],rank=v['rank'],X=v['x'],G=v['g'],
                X_over_G=v['x_over_g'],uniform_over_X=v['saving'],**extra)

def compare_reference(folder,valid,worlds,main):
    # Invalid rows are reproduced for attribution only. Never mix panels in an estimate.
    for name,n in [('summary',27),('worlds',440),('paired',49)]:
        data=rows(folder/(name+'.csv'))
        assert len(data)==n
        for r in data:
            source=r['panel']
            if name=='paired':
                effect=r['effect']
                if source=='RP13B-held':
                    expected=main
                else:
                    bag=valid[source]
                    if effect.endswith('_G-X'):expected=bag[r['pool']+'/'+effect[0]]['X_over_G']
                    else:
                        key=effect.split('_')[-1]
                        expected=bag[r['pool']+'/A'][key]-bag[r['pool']+'/D'][key]
                close([r[k] for k in ['mean','low95','high95']],ci(expected))
            else:
                lookup=r['pool']+'/'+r['arm']
                entry=valid[source][lookup]
                if name=='summary':expected=[x.mean() for x in entry.values()]
                else:
                    ix=worlds[source].index(int(r['world']))
                    expected=[x[ix] for x in entry.values()]
                close([r[k] for k in entry],expected)
    print('OK reference',folder.name,'27 summaries, 440 world rows, 49 contrasts')

def main(folder):
    assert __debug__
    with np.load(A/'observed12.npz') as original:
        world=original['world']
        loss=original['loss']
        # Explicit original coordinates, keeping enemy fixed while switching folds.
        one=loss[:,:,0,:,:].mean(-1)
        two=loss[:,:,1,:,:].mean(-1)
    inputs=json.loads(gzip.decompress((A/'inputs12.json.gz').read_bytes()))
    assert [x['seed'] for x in inputs]==world.tolist()==[int(x['world']) for x in rows(DST/'order.csv')]
    assert len(np.unique(world))==len(world)==16
    a=collect(P/'rp12_transfer.npz',one,two)
    check_tables(a,world)
    legacy=collect(P/'rp12_transfer.npz',loss[:,0].mean(-1),loss[:,1].mean(-1))
    for r in rows(P/'lookback.csv'):
        if r['panel']=='transfer':
            for k,t in legacy[r['model']][0].items():close(t.mean(),r[k])
    anchors={}
    with np.load(A/'scores12.npz') as f:
        for arm in ('V7','Mix-Card','Natural-Card'):
            j=list(f['models']).index(arm)
            z=f['prediction'][:,:,j].transpose(2,0,1,3).astype(float)
            anchors['RP13A/'+arm]=readout(direct(z,one,two))
    with np.load(B/'transfer.npz') as f,np.load(P/'transfer.npz') as g:
        np.testing.assert_array_equal(f['world'],g['world'])
        w=f['world'].tolist()
        control=collect(P/'transfer.npz',f['loss'][:,0].mean(-1),f['loss'][:,1].mean(-1))
    with np.load(B/'held.npz') as f,np.load(P/'held.npz') as g:
        np.testing.assert_array_equal(f['world'],g['world'])
        y=f['loss'].mean(-1)
        p=g['pred'][:,-1].astype(float)
        def mse(z):return ((z-y.mean(1))**2-y.var(1)).mean((0,2,3))
        main=mse(p[:6:2,0])-mse(p[1:6:2,1])
        close(ci(main),json.loads((P/'summary.json').read_text())['held']['mse'])
    for path in (P/'held.npz',P/'transfer.npz'):
        with np.load(path) as f:
            z=f['pred']
            if path.stem=='held':act=np.argsort(z,kind='stable',axis=-1)[...,:1]
            else:act=np.stack(select(z),-1)
            np.testing.assert_array_equal(act,f['action'])
    print('OK RP13B actions all snapshots, held MSE',ci(main))
    if folder:
        assert hashlib.sha256((folder/'check_rp14.py').read_bytes()).hexdigest()==SCRIPT
        for path,digest in json.loads((folder/'inputs.json').read_text()).values():
            assert hashlib.sha256((HERE_REPO/path).read_bytes()).hexdigest()==digest
        valid={'RP12-anchor':anchors}
        worlds={}
        for name,data,ids in [('RP12-corrected',a,world.tolist()),('RP12-legacy-INVALID',legacy,world.tolist()),
                              ('RP13B-transfer',control,w)]:
            valid[name]={k:readout(v) for k,v in data.items()}
            worlds[name]=ids
        for sub in ('reference','recheck14'):
            compare_reference(folder/sub,valid,worlds,main)

HERE_REPO=ROOT.parents[1]
SCRIPT='cc0d1a7dec09b73cf5e826264f7c456807e7824d1e495be31279cb7f72988adc'
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--attachment',type=Path)
    main(ap.parse_args().attachment)
