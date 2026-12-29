"""Compare the unified and dual-path research builds at identical physical entries."""
from report12 import *
def run():
    verify()
    orig=ten.DOC/'FIGHTS.csv'
    assert digest(orig)==ten.get('closed.json')['files']['docs/combat-tree-10/FIGHTS.csv']['sha256']
    first={(r['group'],r['slot']):r for r in table(orig)}
    d=table(DOC/'B6_SLOTS.csv')
    assert len(d)==len(first)==len({(r['group'],r['slot'])for r in d})==4352
    rows=[];flips=[]
    for r in d:
        u=first[r['group'],r['slot']]
        assert u['full']=='1' and all(u[k]==r[k]for k in ('P_hp','P_won','anchor','enc','cell','donor'))
        assert (u['backend']=='v30')==(r['old']=='1')
        q=dict(group=r['group'],slot=r['slot'],cell=r['cell'],donor=r['donor'],enc=r['enc'],
               form='old'if r['old']=='1'else r['codec'],covered=int(r['status']=='complete'),
               T_won=int(r['T_won']),T_hp=int(r['T_hp']),P_won=int(u['T_won']),P_hp=int(u['T_hp']),
               orig=int(u['P_won']),pot=int(r['potions'])if r['potions']else None,pot10=int(u['T_drink']))
        rows.append(q)
        if q['T_won']!=q['P_won']:flips.append(q)
    assert all(q['T_hp']==q['P_hp']for q in rows if q['form']=='old')
    out=[]
    for group in ('all','legacy','fresh'):
        for c in ['all','A1','A2','Boss','other','old','M','H','1Boss_M','1Boss_H',*CELLS]:
            p=[q for q in rows if group in ('all',q['group'])and (c in (
              'all',q['cell'],q['form'],'A'+q['cell'][0],q['cell']+'_'+q['form'])
              or c==('Boss' if q['cell'][1:]=='Boss'else 'other'))]
            if not p:continue
            z=pairs(p,102912+len(out))
            z['dual']=z.pop('P_wins')
            comparable=[q for q in p if q['covered']]
            z.update(original_p=sum(q['orig']for q in p),ok=len(comparable),
                paired_net=sum(q['T_won']-q['P_won']for q in comparable),
                mean_potion_change=round(mean(q['pot']-q['pot10']for q in comparable),6),
                unified_only_vs_both=sum(q['T_won']>max(q['P_won'],q['orig'])for q in p),
                dual_only_vs_both=sum(q['P_won']>max(q['T_won'],q['orig'])for q in p),
                joint_loss_vs_p=sum(q['orig']>max(q['T_won'],q['P_won'])for q in p))
            out.append(dict(group=group,cell=c,n=len(p),**z))
            if group=='all'and c in ('all','Boss','other','1Boss','2Boss'):
                info(c,{k:z[k]for k in ['wins','dual','save','loss','win_low','win_high','gain','low','high']})
    export('DUAL.csv',out)
    export('DUAL_FLIPS.csv',[dict(group=r['group'],cell=r['cell'],slot=r['slot'],enc=r['enc'],form=r['form'],
         covered=r['covered'],unified=r['T_hp'],dual=r['P_hp'],pwon=r['orig'],pot=r['pot']if r['covered']else '',pot10=r['pot10'])for r in flips])
    by=[]
    for enc in sorted(set(q['enc']for q in rows)):
        q=[r for r in rows if r['enc']==enc]
        by.append(dict(cell=q[0]['cell'],enc=enc,n=len(q),unified=sum(r['T_won']for r in q),dual=sum(r['P_won']for r in q),
           save=sum(r['T_won']>r['P_won']for r in q),loss=sum(r['T_won']<r['P_won']for r in q),
           hp=round(mean(r['T_hp']-r['P_hp']for r in q),6)))
    export('DUAL_BY_FOE.csv',by)
if __name__=='__main__':run()
