"""Separate benefits of keeping more cards from benefits of choosing specific cards."""
from statistics13a import *
def main():
    out=[];cases=[]
    for n in (12,10,11):
        panel=load(OUT/f'observed{n}.npz')
        p=load(OUT/f'scores{n}.npz')['prediction']
        order=np.argsort(panel['world'])
        obs=panel['loss'].mean(-1)
        truth=obs.mean(2)
        skip=MOVES==3
        same=(skip[:,None,:]==skip[None,:,:]).all(-1)
        size=(~skip).sum(-1)
        count=size[:,None]==size[None,:]
        assert (same<=count).all()
        def risk(mask):return truth@(mask/mask.sum(1,keepdims=True)).T
        bypattern=risk(same);bycount=risk(count)
        for rule,path in choose(p).items():
            i,j=np.indices(truth.shape[:2])
            def selected(z):
                return z[i[:,:,None,None],j[:,:,None,None],path]
            loss=selected(truth)
            controls=dict(uniform=truth.mean(-1),always_take=truth[...,size==3].mean(-1),
                          first=truth[...,0])
            fields={k:v[:,:,None,None]-loss for k,v in controls.items()}
            fields.update(same_count=selected(bycount)-loss,same_pattern=selected(bypattern)-loss,claimed=size[path])
            for target,idx in [('both',[0,1]),('elite',[0]),('boss',[1])]:
                z=np.stack(list(fields.values()),-1)[order][:,idx].mean((1,3))
                avg=z.mean(0);lo,hi=interval(evaluate(weights(len(order)),z))
                for a,m in enumerate(ARMS):
                    r=dict(panel=n,target=target,method=rule,model=m,worlds=len(order))
                    for b,key in enumerate(fields):
                        r[key]=avg[a,b];r[key+'_lo']=lo[a,b];r[key+'_hi']=hi[a,b]
                    out.append(r)
            if n!=12:continue
            for k,row in enumerate(read(OUT/'inputs12.json.gz')):
                for e,enemy in enumerate(row['enemies']):
                    for a,m in enumerate(ARMS[:5]):
                        for f,init in enumerate(INITS):
                            t=path[k,e,a,f]
                            cards=[row['offers'][u][j] for u,j in enumerate(MOVES[t])]
                            cases.append(dict(seed=row['seed'],enemy=enemy,method=rule,model=m,init=init,path=t,cards=cards,
                                foldA=obs[k,e,0,t],foldB=obs[k,e,1,t],loss=loss[k,e,a,f],pattern_mean=bypattern[k,e,t]))
    table('matched_choices.csv',out)
    table('actions.csv',cases)
if __name__=='__main__':main()
