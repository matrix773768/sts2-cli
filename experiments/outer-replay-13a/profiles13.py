"""Describe historical builds, group offsets and a within-panel leave-one-world-out reference."""
from statistics13a import *
def main():
    items,world,y,p,_=single()
    r=np.arange(len(items));h=np.array([t['history'] for t in items])
    obs=y[r,:,:,h];pred=p[r,:,:,:,h]
    err=pred[:,:,:,:,None]-obs[:,:,None,None,:]
    raw=(err[...,0]*err[...,1]).mean(-1)
    sizes=np.array([len(t['post_names']) for t in items])
    labels={}
    for u in rows(OUT/'exposure.csv'):labels[u['pool'],u['id']]=u
    masks={('all','all'):sizes>0}
    for pool in ['Natural-Card','Mix-Card','Mix-K4','union']:
        sub=[labels[pool,t['id']] for t in items]
        assert all(int(v['size'])==k for v,k in zip(sub,sizes))
        for field in ['seen','name_seen','novel','novel_known']:
            mask=np.array([int(v[field])>0 for v in sub])
            masks[pool,field+'1']=mask
            masks[pool,field+'0']=~mask
    for lo,hi in [(1,15),(16,20),(21,25),(26,1000)]:
        masks['all',str(lo)+'-'+str(hi)]=(sizes>=lo)&(sizes<=hi)
    results=[];groups=[];loo=[]
    for target,j in [('both',[0,1]),('elite',[0]),('boss',[1])]:
        for (pool,name),m in masks.items():
            if m.any():
                z=combine(world[m],raw[m][:,j].mean(1))
                vals=z.mean(0)
                boot=evaluate(weights(len(z)),z)
                ci=interval(boot[:,[0]]-boot)
            for a,arm in enumerate(ARMS):
                rec=dict(pool=pool,feature=name,target=target,worlds=len(set(world[m])),menus=int(m.sum()),model=arm)
                if m.any():
                    rec.update(mse=vals[a],rmse=rmse(vals[a]),gain=vals[0]-vals[a])
                    if len(z)>1:rec.update(lo=ci[0,a],hi=ci[1,a])
                results.append(rec)
        # Product decomposition at fixed world weights, descriptive only.
        freq=Counter(world)
        full=combine(world,raw[:,j].mean(1)).mean(0)
        for depth,label in enumerate(['enemy_window','plus_cap','plus_size']):
            bins=defaultdict(list)
            for i,t in enumerate(items):
                for e in j:
                    key=(t['act'],t['slot'],t['enemies'][e],t['cap'],int(sizes[i]))[:3+depth]
                    bins[key].append((i,e))
            shared=0;rel=0;eligible=0;cross=[]
            for bucket in bins.values():
                i,e=np.array(bucket).T
                wt=np.array([1/freq[world[k]]/len(freq)/len(j) for k in i])
                f=err[i,e]
                c=np.average(f,axis=0,weights=wt)
                shared+=wt.sum()*(c[...,0]*c[...,1]).mean(-1)
                v=f-c
                rel+=wt@((v[...,0]*v[...,1]).mean(-1))
                if len(set(world[i]))>1:
                    eligible+=wt.sum()
                    if not depth:
                        for t,g in zip(i,e):
                            ok=world[i]!=world[t]
                            # Uniform other-world means. Never include another slot from this world.
                            est=combine(world[i[ok]],obs[i[ok],e[ok]]).mean()
                            q=np.prod(est-obs[t,g])
                            cross.append((world[t],np.r_[raw[t,g],q]))
            np.testing.assert_allclose(full,shared+rel,atol=1e-9)
            for a,arm in enumerate(ARMS):
                groups.append(dict(target=target,partition=label,cells=len(bins),multi_world_mass=eligible,model=arm,
                    mse=full[a],group=shared[a],within=rel[a],group_gain=shared[0]-shared[a],within_gain=rel[0]-rel[a]))
            if not depth:
                w,x=zip(*cross)
                values=combine(np.array(w),np.stack(x)).mean(0)
                for arm,q in zip([*ARMS,'LOO'],values):
                    loo.append(dict(target=target,worlds=len(set(w)),questions=len(x),model=arm,mse=q,rmse=rmse(q)))
    table('profiles.csv',results)
    table('offsets.csv',groups)
    table('loo.csv',loo)
if __name__=='__main__':main()
