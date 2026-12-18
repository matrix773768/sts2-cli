"""Reprice only the exposed finite menus. No Q labels from non-P0 rollouts."""
from session import *
from conditional_mc import checked,LABELS
from act2_play import p
def scores():
    p.torch.set_num_threads(1)
    refs={'P0':B40,**{n:a['ckpt'] for n,a in read(R/'cold.json')['selection'].items()}}
    models={}
    for n,z in refs.items():
        x=p.torch.load(open_pin(z),map_location='cpu',weights_only=True)
        m=p.value()
        if 'W160' in n:m.model=type(m.model)(160)
        m.model.load_state_dict(x['weights']);m.model.eval()
        models[n]=m
    return models
def main():
    guard(late=True)
    models=scores();records=[];targets=[];values=[];dev=checked()
    for seed,m in sorted(dev.items()):
        a,b=m['P0-actual'],m['same-menu alternative']
        raw=obj(open_pin(a['reference']))
        keys=[k for version,k,*_ in a['targets'] if version=='P0']
        assert len(set(keys))==8
        z=[]
        for row in (a,b):
            by={k:y for version,k,h,y,loss in row['targets'] if version=='P0'}
            assert set(by)==set(keys)
            z.append([by[k] for k in keys])
        v=[sc.values([a['board'],b['board']],a['deck']) for sc in models.values()]
        legacy=[q['b40'] for q in raw['root']['candidates']]
        assert np.max(np.abs(np.subtract(v[0],legacy)))<=.0005
        values.append(v);targets.append(z)
        records.append(dict(seed=seed,room=a['room'],enc=a['enc'],key_hash=sig(keys),Y0=np.mean(z[0]),Y1=np.mean(z[1]),
               **{f'{n}_{i}':v[j][i] for j,n in enumerate(models) for i in (0,1)}))
    val=np.array(values);tar=np.array(targets)
    assert val.shape==(64,13,2) and tar.shape==(64,2,8)
    truth=tar.mean(2);delta=truth[:,1]-truth[:,0]
    fold=(tar[:,1]-tar[:,0]).reshape(64,2,4).mean(2)
    rows=[]
    for j,n in enumerate(models):
        gap=val[:,j,1]-val[:,j,0];pick=(gap>0) if j else np.zeros(64,bool)
        mask=delta!=0
        rows.append(dict(name=n,menus=64,non_tie=mask.sum(),pred_ties=(gap==0).sum(),correct=((pick==(delta>0))&mask).sum(),
                 accuracy=np.mean(pick[mask]==(delta[mask]>0)),absolute_rmse=np.mean((val[:,j]-truth)**2)**.5,
                 gap_rmse=np.mean((gap-delta)**2)**.5,gap_mae=abs(gap-delta).mean(),
                 cross_mse=np.prod(gap[:,None]-fold,axis=1).mean(),switch=pick.sum(),hp=(pick*delta).mean(),
                 gain_ge5=(pick&(delta>=5)).sum(),loss_ge5=(pick&(delta<=-5)).sum()))
    note=dict(labels=pin(LABELS),both_dead=int((tar.max((1,2))==0).sum()),tie=int((delta==0).sum()),
              folds_agree=int(((fold[:,0]>0)==(fold[:,1]>0)).sum()),folds_nontie=int(np.all(fold!=0,1).sum()),
              cross_policy=float(np.where(fold>0,fold[:,::-1],0).mean()))
    emit('menu.json',note);table('menu.csv',rows);table('menu-rows.csv',records)
    print(note,flush=True)
if __name__=='__main__':main()
