"""Paired outcomes with donor clusters and unchanged denominators."""
from env12 import *
from report11 import pairs
import cross12
def export(file,rows):
    keys=list(dict.fromkeys(k for r in rows for k in r))
    b=csvbytes([{k:r.get(k,'')for k in keys}for r in rows])
    assert not (DOC/file).exists()or (DOC/file).read_bytes()==b
    write(DOC/file,b)
def clusters(group,cell,rows,seed):
    r=pairs(rows,seed)
    return dict(group=group,cell=cell,n=len(rows),**r)
def select(rows,g,c):
    return [r for r in rows if g in ('all',r['group'])and c in ('all',r['cell'],'A'+r['cell'][0],r['cell'][1:],
        'anchor' if r['anchor'] else 'other',r['codec'],'old' if r['old']else 'new')]
def summarize(rows):
    comb=[];results=[]
    for g in ['legacy','fresh','all']:
        for c in ['all','A1','A2',*CELLS,'Boss','Elite','anchor','old','new','M','H']:
            selected=select(rows,g,c)
            if not selected:continue
            n=len(selected);ok=[r for r in selected if r['status']=='complete']
            m=sum(r['codec']=='M'for r in ok)
            cov=dict(group=g,cell=c,n=n,previous=sum(q['prior']for q in selected),packed=m,
              extended=len(ok)-m,gaps=n-len(ok),full=len(ok),coverage=round(100*len(ok)/n,5))
            comb.append(cov)
            results.append(clusters(g,c,selected,20261229+len(comb)))
    return comb,results
def stats(rows):
    live=[a for a in rows if a['status']=='complete']
    sums=Counter()
    for r in live:
        sums.update({k:r[k] for k in 'wall actions menus candidates commits recursive trials columns switch cut steps transitions borrowed exact approx atoms deferred'.split()})
    return dict(fights=len(live),**sums)
def run():
    verify()
    res=get('review.gz')
    assert res['lock']==digest(OUT/'freeze.json') and res['reviewer']==digest(HOME/'audit12.py')
    assert res['cross']==digest(HOME/'cross12.py')
    rows=res['rows']
    a=prev.DOC/'SLOTS.csv'
    assert digest(a)==prev.get('closed.json')['files']['docs/combat-tree-11/SLOTS.csv']['sha256']
    older={(z['group'],z['slot']):z for z in table(a)}
    assert len(rows)==len(older)==4352
    for r in rows:
        z=older[r['group'],r['slot']]
        assert (z['cell'],z['donor'],z['enc'],int(z['P_hp']))==(r['cell'],r['donor'],r['enc'],r['P_hp'])
        r['prior']=int(z['status']=='complete')
        r['retained']=int(r['prior']and r['status']=='complete'and r['codec']=='M')
        r['hp_diff']=r['T_hp']-r['P_hp']
    export('SLOTS.csv',rows)
    cov,out=summarize(rows)
    export('COVERAGE.csv',cov);export('PAIRED.csv',out)
    groups=defaultdict(list)
    for r in rows:groups[r['cell'],r['enc']].append(r)
    foes=[]
    for (cell,name),lst in sorted(groups.items()):
        tight=[q for q in lst if q['prior']and q['status']=='complete']
        foes.append(dict(cell=cell,name=name,n=len(lst),full=sum(r['status']=='complete'for r in lst),
            packed=sum(r['codec']=='M'and r['status']=='complete'for r in lst),
            win=sum(r['T_won']for r in lst),P=sum(r['P_won']for r in lst),hp=round(mean(r['hp_diff']for r in lst),5),
            both=len(tight),before=sum(int(older[r['group'],r['slot']]['T_won'])for r in tight),
            now=sum(r['T_won']for r in tight),paired_p=sum(r['P_won']for r in tight)))
    export('ENCOUNTERS.csv',foes)
    costs=[dict(cell=c,codec=k,**stats([q for q in rows if c in ('all',q['cell']) and k in ('all',q['codec'])]))
           for c in ['all',*CELLS]for k in ['M','H','all']]
    export('WORK.csv',costs)
    G=select(rows,'all','anchor')
    assert len(G)==316
    pres=[a for a in G if 'same'in a]
    mae=mean(abs(a['delta']) for a in pres)if pres else None
    gaps=[r for r in rows if r['status']!='complete']
    sub=[r for r in rows if r['prior'] and r['cell']=='1Boss' and r['status']=='complete']
    gold=dict(n=len(G),complete=len(pres),mae=mae,same=sum(a['same']for a in pres),quotes=sum(a['quotes']for a in pres),
        candidate_total=sum(r['candidates']for r in pres),maxdiff=max([abs(a['delta'])for a in pres],default=None),
        old_same=sum(a.get('same',0)for a in rows))
    gates=dict(strict99=all(r['coverage']>99 for r in cov if r['cell']in ('all',*CELLS)),
        original=len(pres)==316 and mae<=.1,
        stable=all(a['low']>0 and a['win_low']>0 for a in out if a['cell']=='all'))
    check=dict(freeze=res['lock'],review=digest(OUT/'review.gz'),reviewer=res['reviewer'],cross=res['cross'],
        anchor=gold,retained=sum(r['retained']for r in rows),tests=get('tests/'+get('freeze.json')['tag']+'.json'),
        gates=gates,gaps=[(r['group'],r['slot'],r['reason']) for r in gaps],
        oldBoss=dict(n=len(sub),before=sum(int(older[r['group'],r['slot']]['T_won'])for r in sub),
            after=sum(r['T_won']for r in sub),P=sum(r['P_won']for r in sub)))
    info(gold,check['oldBoss'],gates,len(gaps))
    for a in out:
        if a['cell']=='all' or a['group']=='all'and a['cell'] in ('A1','A2','1Boss','2Boss','H','M'):
            info(a['group'],a['cell'],a['n'],a['wins'],a['P_wins'],a['gain'],a['low'],a['win_low'])
    write(DOC/'CHECKS.json',check)
if __name__=='__main__':run()
