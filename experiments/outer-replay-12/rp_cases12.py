"""Post-specified descriptive decomposition. The primary world weights never change."""
from domain12 import *
from rp_table12 import *
from stats12 import interval,order_score
from rp_recover12 import find
KINDS=['same_card','same_skip','other_card','added','skipped']
def kind(i,j):
    if i==j:return 'same_skip' if i==3 else 'same_card'
    if i==3:return 'added'
    if j==3:return 'skipped'
    return 'other_card'
def describe(d):
    info=fast(RES/'questions.json.gz')
    included=sorted(map(int,fast(RES/'primary.json')['worlds']))
    models=d['models'].tolist()
    pred=d['predicted'];a=d['selection'];y=d['net'];dead=d['dead']
    ix=models.index('V7')
    summ=[];cases=[];scores=[]
    for m in models:
        j=models.index(m)
        worlds=[];ranks=[]
        for s in included:
            ids=np.flatnonzero(d['world']==s)
            v=np.zeros((len(KINDS),4))
            rank=[]
            for t in ids:
                item=info['items'][t]
                obs=y[t].mean(axis=(0,1,3))
                p=pred[t,j].mean(axis=1)
                rank.extend([[order_score(o,obs),order_score(o,obs,True),float(i==3),float(i==item['history'])]
                             for o,i in zip(p,a[t,j])])
                for r in range(3):
                    old=a[t,ix,r];new=a[t,j,r]
                    k=KINDS.index(kind(old,new))
                    v[k,0]+=1.
                    v[k,1:3]+=(y[t,:,:,old]-y[t,:,:,new]).mean(axis=(1,2))
                    v[k,3]+=100*(dead[t,:,:,new]-dead[t,:,:,old]).mean()
                if m=='Mix-Card' and (a[t,ix]!=a[t,j]).any():
                    u=find(item['key'])
                    cases.append(dict(seed=s,slot=item['slot'],floor=item['floor'],menu=item['offers'],history=item['history'],
                        options=[o['stored'] for o in u['menus'][0]['options']],deck=u['start']['deck'],cap=u['start']['max'],
                        counters=u['start']['native_counters'],enemies=item['enemies'],v7=a[t,ix],candidate=a[t,j],
                        observed=obs,by_enemy=y[t].mean(axis=(0,3)),by_fold=y[t].mean(axis=(1,3)),mortality=dead[t].mean(axis=(0,1,3)),
                        hp=float(np.mean(obs[a[t,ix]]-obs[a[t,j]]))))
            worlds.append(v/(3*len(ids)))
            ranks.append(np.mean(rank,axis=0))
        avg=np.mean(worlds,axis=0)
        np.testing.assert_allclose(avg[:,0].sum(),1.,atol=1e-10)
        if m=='Mix-Card':
            assert abs(avg[:,1:3].sum()/2-fast(RES/'primary.json')['hp'])<1e-10
        values=np.stack(worlds)[:,:,1:3].mean(-1)
        ci=interval(values)
        for i,label in enumerate(KINDS):
            prob,x,b,mort=avg[i]
            summ.append(dict(model=m,transition=label,probability=prob,contribution=(x+b)/2,
                     low=ci[0,i],high=ci[1,i],A=x,B=b,conditional=(x+b)/(2*prob) if prob else None,dead_pp=mort))
        r=interval(ranks)
        for i,key in enumerate(('rank_cards','rank_against_skip','skipped','same_as_history')):
            scores.append(dict(model=m,measure=key,value=np.mean(ranks,axis=0)[i],low=r[0,i],high=r[1,i]))
    table('changes.csv',summ)
    table('ordering.csv',scores)
    emit('changed_cases.json.gz',sorted(cases,key=lambda z:(z['hp'],z['seed'],z['floor'])))
    print('descriptive changes',len(cases),len(included),flush=True)
if __name__=='__main__':
    gate(0,False)
    with np.load(RES/'panel.npz',allow_pickle=False) as data:describe(dict(data))
