from history_more import *
def records():
    groups=unpack(H/'panels.gz')
    labels=[-99999 if y=='infeasible' else float(__import__('fractions').Fraction(y)) for v in groups for q,w,y in v]
    g2=np.array([q[0]for q,w,y in groups[2]])
    mask=np.array([q[6]for q,w,y in groups[0][::10]],bool)
    allrows=[];sub=[];crit=[];pieces=[]
    for k in [*ARMS,*TREAT]:
        base=get_np(H/'base/0.npz')['grid'][:,:,1:,:].all(-1)
        a=H/k
        trace=np.array(unpack(a/'trace.gz'))
        s=js(a/'summary.json')
        top=s[-1]['step']
        assert len(trace)==top and trace.shape[1]==7 and np.isfinite(trace).all()
        for y0 in s:
            step=y0['step']
            z=get_np(a/f'{step}.npz')
            hits=(z['status']==0)&(np.abs(z['answer']-np.array(labels))<1e-9)
            assert np.isfinite(z['answer']).all() and np.all(z['paid']<=72)
            assert np.array_equal(hits,np.concatenate([z['grid'].reshape(7,-1),z['old'],z['new']],1))
            pair=z['grid'][:,:,1:,:].all(-1)
            assert pair.mean()==y0['both'] and z['new'].mean()==y0['new']
            if k.startswith('token'):assert np.array_equal(pair,base)
            v=trace[:step]
            r=dict(arm=k,step=step,lr=y0['lr'],pool=y0['review'],train_samples=7*24*step,op_labels=int(v[:,3].sum()),pg=int(v[:,5].sum()),vm_steps=int(v[:,4].sum()),old=100*y0['old'],new=100*y0['new'],g9=100*z['new'][:,g2==9].mean(),g10=100*z['new'][:,g2==10].mean(),dual=100*y0['both'],both_total=int(pair.sum()),den=pair.size,retained=int((base&pair).sum()),lost=int((base&~pair).sum()),added=int((~base&pair).sum()),seen_g5=100*z['grid'][:,:,0].all(-1).mean(),normal=100*pair[:,~mask].mean(),order=100*pair[:,mask].mean(),invalid=int((z['status']!=0).sum()))
            allrows.append(r)
            for j,seed in enumerate(y0['seed_order']):
                sub.append(dict(arm=k,step=step,seed=seed,hit=int(pair[j].sum()),n=pair[j].size,pre=int(base[j].sum()),stored=int((base[j]&pair[j]).sum()),new=int(z['new'][j].sum()),new_n=len(g2),old=int(z['old'][j].sum()),old_n=z['old'][j].size))
            for i,g in enumerate((6,7,8,18)):
                pieces.append(dict(arm=k,step=step,attribute=g,both=int(pair[:,:,i].sum()),n=pair[:,:,i].size))
        for target in (95,99):
            ok=[v for v in allrows if v['arm']==k and v['new']>=target]
            crit.append(dict(target=target,arm=k,first=ok[0]['step'] if ok else 'NA',new=ok[0]['new'] if ok else '',dual=ok[0]['dual'] if ok else ''))
    table('switch',allrows);table('switch-seeds',sub);table('switch-matched',crit);table('switch-attr',pieces)
    print('rows',len(allrows),'seed',len(sub),'integer',[(r['arm'],r['first'],round(r['dual'],2)if r['dual']else '-')for r in crit if r['target']==99])
if __name__=='__main__':
    with job('historical-verification'):records()
