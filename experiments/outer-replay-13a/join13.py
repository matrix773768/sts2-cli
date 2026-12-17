"""Bind every decoded row to its pre-existing root and verify the locked transfer readout."""
from base13 import *
def transfer(items,z):
    picks={(k['seed'],k['enemy']):k for k in read(verified(12,'transfer_choices.json.gz'))['items']}
    pred=load(OUT/'scores12.npz')['prediction']
    records={}
    for i,r in enumerate(items):
        for j,e in enumerate(r['enemies']):
            t=z[i,j].mean(2)*[1,100]
            h=r['history']
            actual={'history':h};v={'history':t[:,h]}
            for a in range(2):
                for m,path in choose(pred[i,j,a]).items():
                    name=ARMS[a]+'_'+m
                    actual[name]=path.tolist()
                    v[name]=t[:,path].mean(1)
                    for b,k in enumerate(path):v[name+'#'+str(b)]=t[:,k]
            for m in ['M','X']:
                name=m+'8'
                k=choose(np.pad(t[::-1,:,0],((0,0),(20,0))))[m]
                actual[name]=k.tolist()
                v[name]=t[[0,1],k]
            a=picks.pop((r['seed'],e))
            assert all(actual[k]==a[k] for k in actual) and len(a)==len(actual)+3
            for k,b in v.items():records.setdefault((r['seed'],k),[]).append(b)
    assert not picks
    d={(s,k):np.mean(b,0) for (s,k),b in records.items()}
    dif=[]
    for rec in rows(verified(12,'transfer_worlds.csv')):
        s=int(rec['seed'])
        # RP12 reports HP saved but death rate change (positive means more deaths).
        f=(d[s,rec['control']]-d[s,rec['method']])*[1,-1]
        dif.extend(abs(float(rec[k])-c) for k,c in zip(['A','B','hp','dead_pp'],[*f[:,0],*f.mean(0)]))
    assert len(dif)==43*16*4 and max(dif)<1e-9
    return dict(values=len(dif),error=max(dif),picks=32)
def join(n):
    r=n or 12
    items=read(OUT/f'inputs{n}.json.gz')
    meta=read(OUT/f'receipts{r}.json')
    z=[];keys=[set(),set()]
    for g in (['TA','TB'] if n==12 else ['A','B']):
        f=WORK/f'raw{r}{g}.npz'
        ent,=[k for k in meta['rows'] if k['phase']==g]
        assert ent['result']==sha(f)
        raw=load(f);ix={tuple(a):i for i,a in enumerate(raw['key'])}
        order=[[ix.pop((row['id'],e)) for e in row['enemies']] for row in items]
        assert not ix
        z.append(raw['y'][order])
        for key in raw['conditions'].reshape(-1,2):
            for k,b in enumerate(key):
                if b:
                    assert b not in keys[k]
                    keys[k].add(b)
    y=np.stack(z,2)
    assert len(keys[0])==len(keys[1])==np.isfinite(y[...,0]).sum()//y.shape[3]
    assert np.isin(y[...,1][np.isfinite(y[...,1])],[0,1]).all()
    info=dict(keys=len(keys[0]),worlds=len(set(t['seed'] for t in items)),
              rows=int(np.isfinite(y[...,0]).sum()),missing=int(np.isnan(y[...,0]).sum()))
    if not n:
        ref=load(verified(12,'panel.npz'))
        for k,name in enumerate(['net','dead']):
            np.testing.assert_array_equal(y[...,k],ref[name].swapaxes(1,2))
        assert info['missing']==32
    else:
        seeds=np.array([u['seed'] for u in items])
        assert len(set(seeds))==len(items) and y.shape==(len(items),2,2,64,8,2)
        assert np.isfinite(y).all() and (y==np.rint(y)).all() and abs(y).max()<32767
        if n==11:
            ref=load(verified(n,'panel.npz'))
            ids=list(map(int,ref['world']))
            o=[ids.index(s) for s in seeds]
            np.testing.assert_array_equal([u['history'] for u in items],ref['history'][o])
            for k,name in enumerate(['loss','dead']):
                np.testing.assert_array_equal(y[...,k],ref[name][o].swapaxes(-1,-2))
        if n==12:info.update(transfer(items,y))
        array(f'observed{n}.npz',world=seeds,loss=y[...,0].astype('int16'),dead=y[...,1].astype('uint8'))
    return info,keys
if __name__=='__main__':
    audit={};seen=[set(),set()]
    for n in (0,12,11,10):
        info,keys=join(n)
        print(n,info,flush=True)
        for i,group in enumerate(keys):
            info[['engine_overlap','actor_overlap'][i]]=len(group&seen[i])
            seen[i].update(group)
        audit[n]=info
    emit('lineage.json',audit)
