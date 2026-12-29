"""Exploratory decomposition only. Whole-run deltas cannot be credited to one move."""
from quality_d2 import *
def cases():
    rows=[];sides=[]
    for orig in get('sample.json')['roles']['confirm']:
        key=orig['id'];series=get('series/'+key+'.gz');arms=series['runs']
        u,b=arms['test'].get('result'),arms['b'].get('result')
        if b is None or u is None or b['tape']==u['tape']:continue
        assert u['arm']==b['arm']=='H'
        idx=next(j for j,(i,k)in enumerate(zip(b['tape'],u['tape'])) if i!=k)
        a,t=[w['rows'][idx] for w in (b,u)]
        assert a['hp']==t['hp']and a['t']==t['t']
        at=next((i for i,x in enumerate(get('base/'+key+'.gz')['roots']) if x['at']==idx),None)
        def label(e):
            return (e['card']or{}).get('kind','')
        z=dict(id=key,cell=orig['cell'],enc=series['enc'],turn=a['t'],action_index=idx,currentHP=a['hp'],
               b=a['op'],bCard=label(a),test=t['op'],testCard=label(t),old=b['settled'],new=u['settled'],
               delta=u['settled']-b['settled'],dPaid=u['paid']-b['paid'],dDrink=u['drink']-b['drink'],joint=int(u['won']and b['won']),
               point='',oldDecision='',newDecision='',oldPre='',newPre='',dU='',dSurvival='',dHP='')
        if at is not None and a['s']and t['s']:
            point=key+('-mid'if at else'-open')
            r=dict(key=point)
            old,l,s,x=prepare(r,128);new=trial_at(r,'test')['trace'];assert l
            p=old['post'];q=new['post']
            assert a['s']['j']==p and t['s']['j']==q
            z.update(point=point,oldDecision=p,newDecision=q,oldPre=old['pre'],newPre=new['pre'])
            if len(x)==128:
                z.update(dU=avg(value(k[q],l)-value(k[p],l)for k in x),
                   dSurvival=avg(int(k[q]>0)-int(k[p]>0)for k in x),dHP=avg(k[q]-k[p]for k in x))
            for j in sorted(set([p,q])):
                v,w=old['menu'][j],new['menu'][j];assert v[0]==w[0]
                sides.append(dict(id=key,point=point,j=j,path=str(v[0]),static=v[1]/1000,bValue=v[2]/1000,testValue=w[2]/1000,
                  bFrozen=v[3]/1000,testFrozen=w[3]/1000,bGap=v[7][6],testGap=w[7][6],bChildren=v[-1],testChildren=w[-1]))
        rows.append(z)
    export('DIVERGENCE.csv',rows);export('EXAMPLES.csv',sides)
    info(len(rows),sum(r['point']!=''for r in rows))
if __name__=='__main__':cases()
