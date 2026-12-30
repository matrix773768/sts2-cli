"""List every win reversal relative to T and actual policy versus competitors."""
from resourceenv import *
from summres import ci
from statistics import mean
from collections import defaultdict
def details():
    f=get('freeze.json');cluster=defaultdict(lambda:defaultdict(list));flips=[];sums=[]
    def account(layer,arm,vs,r,i,a,b):
        first=a['result'];second=b['result']
        hp=first['settled']-second['settled'];w=int(first['won'])-int(second['won'])
        x=dict(hp=hp,win=w,pots=first['drink']-second['drink'],U=hp+46*w)
        for m,q in x.items():cluster[(layer,arm,vs,m)][r['i']].append(q)
        if w:
            flips.append(dict(stage=layer,id=r['id'],col=i,arm=arm,vs=vs,from_hp=second['settled'],to_hp=first['settled'],
                outcome='rescue'if w>0 else'loss',delta=x['U'],potion_change=x['pots']))
    for r in f['rows']:
        h=r['id']
        for k in range(f['columns']):
            d=get(f'score/{h}-{k}.gz')
            a=d['runs'];p=a[d['actual']]
            for opp in ['00','X','x24']:
                account('paired','policy',opp,r,k,p,a[opp])
            for arm in ('X','x24'):account('paired',arm,'00',r,k,a[arm],a['00'])
            for arm,opp in [('01','00'),('10','00'),('11','00'),('11','01'),('11','10')]:
                account('diagnostic',arm,opp,r,k,a[arm],a[opp])
            account('diagnostic','11','preselected',r,k,a['11'],a[d['single']])
        a=get(f'native/full/main/{h}.gz')['runs']
        for arm in a:
            if arm!='T':account('native',arm,'T',r,'entry',a[arm],a['T'])
        for arm in ['one','whole']:
            for opp in ['P','X','x24','Z']:
                account('native',arm,opp,r,'entry',a[arm],a[opp])
        account('native','whole','one',r,'entry',a['whole'],a['one'])
    for (stage,arm,opp,key),rows in cluster.items():
        assert len(rows)==30 and all(len(v)==(1 if stage=='native'else 8)for v in rows.values())
        ids=[r['i']for r in f['rows']]if stage=='native'else sorted(rows)
        stats=ci([mean(rows[k])for k in ids])
        if key=='win':
            assert sum(sum(v)for v in rows.values())==sum((1 if t['outcome']=='rescue'else -1)for t in flips if
                (t['stage'],t['arm'],t['vs'])==(stage,arm,opp))
        sums.append(dict(stage=stage,arm=arm,vs=opp,field=key,**stats))
    export('FLIPS.csv',flips);export('INTERVALS.csv',sums)
    info(len(flips),len(sums))
if __name__=='__main__':details()
