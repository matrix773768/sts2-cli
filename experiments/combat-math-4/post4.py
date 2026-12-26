"""Post-hoc error attribution at the best and worst R paired results, no new battles."""
from trial4 import *
from judge4 import judge
def main():
    pairs=[(j,r)for j,r in enumerate(math3.read(D4/'PAIRS.csv'))if r['cell']=='1']
    rows=[]
    for fn in (min,max):
        j,r=fn(pairs,key=lambda x:int(x[1]['saving']))
        v=read(Z4/f'pairs/{j}.gz')['runs']
        a,b=[next(t for t in v[k]['row']['parts']if t['at']==int(r['first']))for k in ('D2','C1')]
        assert a['root']==b['root']and a['hp']==b['hp']
        n='fork-'+r['s']
        root=dict(name=n,st=a['root'],hp=a['hp'],public=sha(raw([a['root'],a['hp']])),mask=4)
        put4(f'fork/{n}.gz',root);judge(root)
        q=read(Z4/f'proof/{n}.gz')
        assert q['lo']==q['hi']and q['mass']=='0'
        record=dict(master=r['s'],at=int(r['first']),hp=a['hp'],public=root['public'],V=q['lo'],best=dp.show(q['path']),real_saving=int(r['saving']))
        for k,t in [('D2',a),('C1',b)]:
            path=show(t['tries'][0]['path']);c,l,h=q['options'][path];assert l==h
            record.update({k:path,k+'_Q':l,k+'_regret':float(F(l)-F(q['lo'])),k+'_paid':c})
        print(record);rows.append(record)
    table(D4/'FORKS.csv',rows)
if __name__=='__main__':main()
