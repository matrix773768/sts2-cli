"""Secondary question only. Read the old fresh panel after freezing the new world roster."""
from corerun import *
import numpy as np
def study():
    seal=ten.get('closed.json')
    assert digest(ten.OUT/'closed.json')==TEN
    assert digest(ten.OUT/'inventory.gz')==seal['inventory']['sha256']
    inventory=ten.get('inventory.gz')
    assert digest(ten.DOC/'FIGHTS.csv')==seal['files']['docs/combat-tree-10/FIGHTS.csv']['sha256']
    assert digest(ten.OUT/'assignment.json')=='bdce6b50bb4ceb573fe3392598ce12535a28457112d1235466e4c86137a32178'
    orig={x['slot']:x for x in table(ten.DOC/'FIGHTS.csv')if x['group']=='fresh'}
    prior={};lines=[]
    for ent in ten.get('assignment.json')['fresh']:
        i=ent['i']
        if i not in prior:
            k=f'p2/fresh/{i:04}.gz'
            assert digest(ten.OUT/k)==inventory['run01/'+k]['sha256']
            prior[i]=ten.get(k)
        x=prior[i];w=x['world'];a=w['settled'][ent['j']];b=orig[ent['slot']]
        assert x['verified'] in ('FULL','FULL-prefix')
        assert sha(raw([w['world'],w['tape'][:a['entry_step']]]))==ent['entry_sha256']
        assert b['donor']==ent['donor']==sha(x['master'].encode())[:16] and b['full']=='1'
        assert b['enc']==a['enc'] and int(b['entry'])==a['entry']
        lines.append(dict(slot=b['slot'],cell=b['cell'],donor=b['donor'],P_win=int(b['P_won']),L_win=int(a['win']),
                     P_hp=int(b['P_hp']),L_hp=a['hp'],P_pot=int(b['P_drink']),L_pot=a['potions']))
    assert len(lines)==2048 and len(prior)==435
    out=[]
    for label in ['all']+CELLS:
        rows=[x for x in lines if label=='all'or x['cell']==label]
        clusters=defaultdict(lambda:np.zeros(4))
        for x in rows:
            clusters[x['donor']]+=np.array([x['P_'+k]-x['L_'+k]for k in ['win','hp','pot']]+[1])
        v=np.stack([clusters[k]for k in sorted(clusters)])
        rng=np.random.default_rng(53510)
        reps=np.vstack([v[i].sum(1)for i in np.array_split(rng.integers(len(v),size=(9999,len(v))),40)])
        bounds=np.percentile(reps[:,:3]/reps[:,3:],(2.5,97.5),axis=0)
        r=dict(cell=label,n=len(rows),donors=len(v),P=sum(z['P_win']for z in rows),L=sum(z['L_win']for z in rows),
            rescue=sum(z['P_win']>z['L_win']for z in rows),loss=sum(z['P_win']<z['L_win']for z in rows))
        for j,k in enumerate(['win','hp','pot']):
            r.update({k:v[:,j].sum()/len(rows),k+'_lo':bounds[0,j],k+'_hi':bounds[1,j]})
        out.append(r)
    report('P_ALL96.csv',out)
    save('historical.gz',orjson.dumps(lines));info(out[0])
if __name__=='__main__':study()
