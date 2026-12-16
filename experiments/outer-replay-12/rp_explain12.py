"""Post-hoc descriptive attribution by target without changing the deployed joint choice.
Each world has one vote. Slots that do not exist never become extra observations.
"""
from domain12 import *
from rp_table12 import *
from stats12 import interval,order_score
def run(d):
    reference=fast(RES/'primary.json')
    slots=fast(RES/'questions.json.gz')['items']
    methods=d['models'].tolist()
    iv=methods.index('V7')
    y=d['net'];dead=d['dead']
    roster=sorted(map(int,reference['worlds']))
    subjects=[np.flatnonzero(d['world']==s) for s in roster]
    rows=[];marginal=[]
    labels=['act1early','act1late','act2early','act2late']
    for arm in ('Mix-Card','Natural-Card','Mix-Abs','Mix-K4'):
        other=methods.index(arm)
        u=np.zeros((len(roster),4,2,6))
        for i,b in enumerate(subjects):
            for t in b:
                ix=(slots[t]['act']-1)*2+slots[t]['slot']
                for k in range(2):
                    old=d['selection'][t,iv];new=d['selection'][t,other]
                    a=y[t,:,k].mean(axis=2);m=dead[t,:,k].mean(axis=2)*100
                    diff=a[:,old]-a[:,new]
                    u[i,ix,k]=[1.,*diff.mean(1),np.mean(m[:,new]-m[:,old]),float(dead[t,:,k].all()),float((old!=new).mean())]
        weighted=u/u[...,0].sum((1,2))[:,None,None,None]
        for s in list(range(4))+[4]:
            for k in (0,1,2):
                mask=np.ones((4,2),bool)
                if s<4:mask[np.arange(4)!=s]=False
                if k<2:mask[:,1-k]=False
                w=weighted[:,mask].sum(1)
                w0=u[:,mask].sum(1)
                have=w0[:,0]>0
                conditional=w0[have,1:]/w0[have,:1]
                dHP=conditional[:,:2].mean(1)
                contribution=w[:,1:3].mean(1)
                bounds=interval(dHP)
                allbounds=interval(contribution)
                key=dict(arm=arm,when=(labels+['all'])[s],enemy=['elite','boss','both'][k])
                rows.append(dict(**key,n=sum(have),items=int(w0[:,0].sum()),hp=dHP.mean(),low=bounds[0],high=bounds[1],
                     foldA=conditional[:,0].mean(),foldB=conditional[:,1].mean(),death=conditional[:,2].mean(),
                     all_dead=conditional[:,3].mean(),switch=conditional[:,4].mean(),
                     contribution=contribution.mean(),clow=allbounds[0],chigh=allbounds[1]))
                if s==4 and k==2 and arm=='Mix-Card':
                    np.testing.assert_allclose(dHP.mean(),reference['hp'],rtol=0,atol=1e-12)
        if arm=='Mix-Card':
            # Leave the entire first early slot out, then recompute weights per world.
            for which,mask in [('outside_1_early',np.array([0,1,1,1])),('only_late',np.array([0,1,0,1]))]:
                z=u[:,mask.astype(bool)].sum((1,2))
                z=z[z[:,0]>0]
                hp=z[:,1:3]/z[:,:1]
                b=interval(hp.mean(1))
                marginal.append(dict(slice=which,n=len(z),questions=int(z[:,0].sum()/2),hp=hp.mean(),
                    low=b[0],high=b[1],A=hp[:,0].mean(),B=hp[:,1].mean()))
    table('attribution.csv',rows)
    table('posthoc.csv',marginal)
if __name__=='__main__':
    gate(0,False)
    with np.load(RES/'panel.npz',allow_pickle=False) as d:run(dict(d))
