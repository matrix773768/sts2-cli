"""Conditional strength on completed rows only. All assigned rows count for coverage."""
from env11 import *
import numpy as np
def pairs(rows,seed):
    keys=sorted({(q['group'],q['donor'])for q in rows})
    ix={k:i for i,k in enumerate(keys)}
    arr=np.zeros((len(ix),3))
    for q in rows:
        arr[ix[q['group'],q['donor']]]+=(q['T_hp']-q['P_hp'],q['T_won']-q['P_won'],1)
    n=len(ix);rng=np.random.default_rng(seed)
    draws=[]
    for j in range(0,9999,96):
        d=arr[rng.integers(0,n,(min(96,9999-j),n))].sum(axis=1)
        draws.append(d[:,:2]/d[:,2:])
    lo,hi=np.quantile(np.vstack(draws),[.025,.975],axis=0)
    return dict(donors=n,wins=sum(r['T_won']for r in rows),P_wins=sum(r['P_won']for r in rows),
        save=sum(r['T_won']>r['P_won']for r in rows),loss=sum(r['T_won']<r['P_won']for r in rows),
        win_low=round(float(lo[1])*100,4),win_high=round(float(hi[1])*100,4),
        gain=round(mean(r['T_hp']-r['P_hp']for r in rows),6),
        low=round(float(lo[0]),6),high=round(float(hi[0]),6))
def export(name,rows):
    b=csvbytes(rows)
    assert not (DOC/name).exists()or (DOC/name).read_bytes()==b
    write(DOC/name,b)
def report():
    verify()
    result=get('review.gz')
    assert digest(HOME/'audit11.py')==result['reviewer'] and digest(OUT/'freeze.json')==result['lock']
    rows=result['rows']
    assert len(rows)==4352
    complete=[r for r in rows if r['status']=='complete']
    g=[r for r in rows if r['anchor']]
    assert len(g)==316 and all(r['old']for r in g)
    data=[];comp=[]
    for group in ('legacy','fresh','all'):
        selected=[r for r in rows if group in ('all',r['group'])]
        for cell in ['all','A1','ordinary',*CELLS]:
            part=[r for r in selected if cell in ('all',r['cell']) or (cell=='A1'and r['cell'][0]=='1')
                  or (cell=='ordinary' and r['cell']in CELLS[:2])]
            p=[r for r in part if r['status']=='complete']
            gaps=sum(r['status']=='gap' for r in part)
            data.append(dict(group=group,cell=cell,n=len(part),original=sum(r['old']for r in part),
                complete=len(p),added=sum(not r['old']for r in p),unsupported=len(part)-len(p)-gaps,gaps=gaps,
                coverage=round(100*len(p)/len(part),4)))
            if not p:continue
            for region,b in [('completed',p),('original',[r for r in p if r['old']]),('new',[r for r in p if not r['old']])]:
                if b and (region=='completed' or len(b)<len(p)):
                    comp.append(dict(group=group,cell=cell,region=region,n=len(b),**pairs(b,11000+len(comp))))
    names='group slot cell donor enc status old anchor reason tags P_hp P_won P_paid T_hp T_won T_paid steps roots candidates random_edges rollbacks drinks discard same quotes delta step hash'.split()
    export('SLOTS.csv',[{k:r.get(k,'') for k in names}for r in rows])
    export('COVERAGE.csv',data)
    export('PAIRED.csv',comp)
    export('MISSING.csv',[dict(cell=cell,reason=k,n=n) for cell in CELLS
        for k,n in Counter((r['reason'].split('|')[0]if r['reason']!='roster'else 'roster.'+r['enc'])
                           for r in rows if r['cell']==cell and r['status']=='unsupported').most_common()])
    summary=dict(assigned=len(rows),complete=len(complete),step_gaps=sum(r['status']=='gap'for r in rows),
        refused=sum(r['status']=='unsupported'for r in rows),prior=sum(r['old']for r in rows),
        old_completed=sum(r['old']for r in complete),old_paths=sum(r.get('same',0)for r in complete),
        old_quotes=sum(r.get('quotes',0)for r in complete),added=sum(not r['old']for r in complete),
        anchor=len(g),anchor_paths=sum(r.get('same',0)for r in g),anchor_quotes=sum(r.get('quotes',0)for r in g),
        anchor_candidates=sum(r.get('candidates',0)for r in g),anchor_abs_max=max(abs(r['delta'])for r in g),
        anchor_mae=mean(abs(r['delta'])for r in g),anchor_mean=mean(r['delta'] for r in g),
        expanded_tags=dict(Counter(t for r in complete if not r['old'] for t in r['tags'].split('|')if t)),
        **{k:sum(r[k] for r in complete)for k in ('steps','roots','candidates','random_edges','rollbacks')},
        freeze=result['lock'],review=digest(OUT/'review.gz'),reviewer=result['reviewer'])
    write(DOC/'CHECKS.json',json.dumps(summary,indent=2,sort_keys=True).encode()+b'\n')
    info(summary)
    for r in data:
        if r['group']=='all':print(r)
    for r in comp:
        if r['group']=='all' and r['cell'] in ('all','1Boss','1Elite','ordinary'):print(r)
if __name__=='__main__':report()
