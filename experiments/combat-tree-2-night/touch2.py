"""Mechanism-enriched development only. No change to transfer or official split."""
from testpause import *
from source import blocked
DIR='touch'
V='v41'
CODES=['TouchOfInsanity','GamblersBrew']
def draw():
    t=base();view=t.access.load_dev()
    keepers={v['rank']for v in t.csvread(t.D/'ELIGIBILITY.csv')if v['decision']=='keep'}
    owners=t.owners()
    counts=Counter();keys=set()
    for r in t.authorized():
        if r['rank']not in keepers or not set(CODES).intersection(r['pots']):continue
        assert not blocked(r)
        t.access.require_dev(view,r['entry'],r['donor'])
        counts['public']+=1
        if t.donor(r)in owners:counts['old_reserved']+=1;continue
        keys.add(r['rank'])
    pool=get('panel.gz')
    studies=set(pool['taken'])|{r['donor']for r in pool['items']}
    out=[];seen=set()
    for r,g,_ in t.verify_all(keys):
        if g.init[124]:counts['life']+=1;continue
        a=sha(raw([list(g.code),list(g.init)]))
        if a in seen:counts['alias']+=1;continue
        seen.add(a)
        pot,=set(r['pots'])&set(CODES)
        v=dict(**t.info([r])[0],code=list(g.code),state=list(g.init),cards=r['cards'],pots=r['pots'],public=r['public'],pot=pot,previous=t.donor(r)in studies)
        out.append(v)
    assert len(out)+sum(counts[k]for k in ('old_reserved','life','alias'))==counts['public']
    print(counts,Counter((r['pot'],r['room'])for r in out))
    save(DIR+'/pool.gz',dict(items=out,counts=counts,prior=pin(OUT/'panel.gz')))
def grid2(pot):
    return {nm:study(limb(58),k)for nm,k in [('base',0),('add',2),('control',8)]if pot==CODES[0] or k!=8}
def batch(tag=V,amount='16'):
    p=get(DIR+'/pool.gz');n=int(amount)
    keep(DIR+'/focus.json',dict(pool=pin(OUT/DIR/'pool.gz'),executable=pin(executable(tag)),n=n,
         scripts=[pin(HOME/(k+'.py'))for k in ['touch2','laps','testpause']],data='post hoc mechanism-enriched DEV. Reuse allowed, not a transfer test. No timing claims.',
         arms={k:{a:asdict(q)for a,q in grid2(k).items()}for k in CODES}))
    for pot in CODES:
        rows=[r for r in p['items']if r['pot']==pot]
        collect(DIR+'/'+pot,tag,grid2(pot),rows,n,5,'TREE-2/practice/choices')
def report():
    data=[];summ=[]
    lookup={r['rank']:r for r in get(DIR+'/pool.gz')['items']}
    for pot in CODES:
        d=dataset(DIR+'/'+pot)
        by=defaultdict(list)
        for x in d:
            assert x['win']==1
            by[x['rank'],x['arm']].append(x)
        for (k,a),q in by.items():
            r=lookup[k]
            sets={list(t['word'].to_bytes(t['len'],'little')).__str__()for t in q}
            assert len(sets)==1
            row=dict(pot=pot,room=r['room'],rank=k,donor=r['donor'],arm=a,previous=int(r['previous']),n=len(q),
                base=fmean(t['paid']for t in by[k,'base']),paid=fmean(t['paid']for t in q),path=sets.pop(),use=fmean(t['pots']for t in q))
            data.append(dict(row,gain=row['base']-row['paid']))
        for room in ['Normal','Weak']:
            for a in grid2(pot):
                if a=='base':continue
                for panel in ['all','other']:
                    d=[x for x in data if (x['pot'],x['room'],x['arm'])==(pot,room,a)and (panel=='all'or x['rank']!='19706')]
                    if not d:continue
                    g=defaultdict(list)
                    for x in d:g[x['donor']].append(x['gain'])
                    y=dict(pot=pot,room=room,arm=a,group=panel,inputs=len(d),pairs=sum(x['n']for x in d),**boot({k:fmean(x)for k,x in g.items()}))
                    summ.append(y)
                    print(pot,room,a,panel,len(d),y['donors'],*[round(y[t],3)for t in ['gain','ci025','ci975']])
    table('TOUCH.csv',data);table('TOUCH-SUMMARY.csv',summ)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
