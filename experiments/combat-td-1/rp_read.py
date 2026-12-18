"""Post hoc readout of the same sealed two-choice menus. No policy changes or extra battles."""
from night import *
from act2_play import p
from library import digest
DIR=X/'paired'
def scorers():
    p.torch.set_num_threads(1)
    models={}
    for n,ref in {'P0':read(POLICY)['b40'],**{k:v['ckpt'] for k,v in read(JOB/'training/cold.json')['models'].items()}}.items():
        model=p.value()
        model.model.load_state_dict(p.torch.load(open_pin(ref),map_location='cpu',weights_only=True)['weights'],strict=True)
        model.model.eval()
        models[n]=model
    assert len({id(t.model) for t in models.values()})==3
    return models
def readout():
    gate(1000000000,True)
    models=scorers();items=obj(DIR/'shared-C-mc.json.gz')['labels']
    scores=[];truth=[];rows=[];cal=[];eps=[]
    for i in range(0,len(items),2):
        left,right=items[i:i+2]
        assert left['reference']==right['reference'] and left['seed']==right['seed'] and left['deck']==right['deck']
        raw=obj(open_pin(left['reference']))
        endpoints=[left['board'],right['board']]
        vals=[m.values(endpoints,left['deck']) for m in models.values()]
        native=[q['b40'] for q in raw['root']['candidates']]
        eps.append(float(max(np.abs(np.subtract(vals[0],native)))))
        assert np.allclose(vals[0],native,atol=.0005,rtol=0)
        # Matched P0 reference on both alternatives. Other continuations do not enter calibration.
        y=np.array([[v[3] for v in a['targets'] if v[0]=='P0'] for a in (left,right)])
        assert y.shape==(2,8)
        scores.append(vals);truth.append(y)
        rows.append(dict(seed=left['seed'],room=left['room'],enc=left['enc'],partition=left['partition'],
                   Y0=y[0].mean(),Y1=y[1].mean(),**{f'{k}_{j}':vals[h][j] for h,k in enumerate(models) for j in (0,1)}))
    q=np.asarray(scores);z=np.asarray(truth)
    assert q.shape==(64,3,2) and np.all(q[:,0,0]>=q[:,0,1]-.0005)
    y=z.mean(2);g=y[:,1]-y[:,0]
    fold=(z[:,1,:]-z[:,0,:]).reshape(-1,2,4).mean(2)
    flip=np.mean(np.where(fold>0,fold[:,::-1],0),axis=1)
    rng=np.random.default_rng(20261218)
    boot=rng.integers(len(q),size=(20000,len(q)))
    def report(name,k,v):
        lo,hi=np.percentile(v[boot].mean(axis=1),[2.5,97.5])
        cal.append(dict(model=name,stat=k,mean=float(v.mean()),lo=float(lo),hi=float(hi)))
    report('two-fold','finite_menu_HP',flip)
    report('two-fold','both_dead',(z.max((1,2))==0).astype(float))
    report('two-fold','same_preference',((fold[:,0]>0)==(fold[:,1]>0)).astype(float))
    for j,n in enumerate(models):
        diff=q[:,j,1]-q[:,j,0]
        keep=(diff>0) if j else np.zeros(len(q),bool)
        report(n,'alternative_chosen',keep.astype(float))
        report(n,'HP_vs_fixed',g*keep)
        report(n,'cost_ge5',(keep&(g<=-5)).astype(float))
        report(n,'MSE_absolute',np.mean((q[:,j]-y)**2,axis=1))
        report(n,'bias',np.mean(q[:,j]-y,axis=1))
        report(n,'MSE_gap',(diff-g)**2)
        report(n,'cross_gap',(diff-fold[:,0])*(diff-fold[:,1]))
    report('TD-vs-MC','MSE_absolute',(np.mean((q[:,2]-y)**2,axis=1)-np.mean((q[:,1]-y)**2,axis=1)))
    report('TD-vs-MC','MSE_gap',(q[:,2,1]-q[:,2,0]-g)**2-(q[:,1,1]-q[:,1,0]-g)**2)
    table('posthoc-menu.csv',rows);table('posthoc-comparison.csv',cal)
    print(max(eps),[(v['model'],v['stat'],round(v['mean'],4)) for v in cal if v['stat'] in ('HP_vs_fixed','finite_menu_HP','alternative_chosen')])
if __name__=='__main__':readout()
