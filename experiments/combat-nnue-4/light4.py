"""Standalone standard-library audit of the per-condition light tables.
Pass a tables directory or use the neighboring docs/combat-nnue-4.
Rebuild plan and results from separate sources, then run the paired reader."""
import csv, math, sys, tempfile
from pathlib import Path
from statistics import fmean
from collections import defaultdict,Counter
import paired4 as kit

def check(root=None):
    d=Path(root) if root else Path(__file__).resolve().parents[2]/'docs/combat-nnue-4'
    def table(name):
        with (d/(name+'.csv')).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
    def same(x,y):assert math.isclose(float(x),float(y),abs_tol=1e-8),(x,y)
    roster=table('ROSTER')
    unique=[x for x in roster if x['group'] in ('L','R')]
    assert len(unique)==len({x['donor'] for x in unique})==len({x['rank'] for x in unique})==272
    assert Counter(x['group'] for x in roster)==dict(L=176,R=96,H=38,physical=76)
    for g in ('H','physical'):
        assert {x['rank'] for x in roster if x['group']==g} <= {x['rank'] for x in roster if x['group']=='L'}
    trained=['B4','B8','B16','B32','B64','Only','Focus','Rand','Raw','Same']
    assert not {'5786','24978','24986'}.intersection(x['rank'] for x in roster)
    rows=table('PAID');panels=table('PAIRED');summary=table('AVERAGES')
    metrics=Counter()
    assert len(rows)==272*16+38*8
    mapping={}
    for row in rows:
        assert not row['unfinished']
        j=row['entry'],row['condition']
        if row['group']=='H':
            assert all(row[k]==mapping[j][k] for k in ['mu','G1','G3a']+[a+s for a in trained for s in 'abc'])
        else:
            assert j not in mapping
            mapping[j]=row
    with tempfile.TemporaryDirectory() as folder:
        for group in ['L','R','H']:
            for room in ('Normal','Weak'):
                subset=[r for r in roster if r['room']==room and r['group']==group]
                def relevant(v):return v['room']==room and v['group']==group
                p=Path(folder)/'plan.csv';t=Path(folder)/'actual.csv'
                with p.open('w',newline='') as f:
                    w=csv.writer(f);w.writerow(kit.KEY)
                    for r in subset:
                        for i in range(8 if group=='H' else 16):w.writerow([r['donor'],r['rank'],i])
                arms=['mu','G1','G3a']+trained+(['T','TG'] if group=='H' else [])
                with t.open('w',newline='') as f:
                    w=csv.writer(f);w.writerow((*kit.KEY,'arm','seed','paid','status'))
                    for r in filter(relevant,rows):
                        for a in arms:
                            for s in ('abc' if a in trained else '*'):
                                w.writerow([*(r[k] for k in kit.KEY),a,s,r[a if s=='*' else a+s],'ok'])
                                if group!='H' or a in ('T','TG'):metrics['unique_battles']+=1
                plan,data=kit.read(p,t,set(arms),list('abc'))
                for row in filter(relevant,summary):
                    name=row['arm']
                    if name in arms:
                        points=[v for (m,s),z in data.items() if m==name for v in z.values()]
                    else:points=list(data[name[:-1],name[-1]].values())
                    assert len(points)==int(row['runs'])
                    same(row['paid'],fmean(points))
                    metrics['means']+=1
                for a in ('B8a','Focusa'):
                    data[a,'*']=data[a[:-1],a[-1]]
                for row in filter(relevant,panels):
                    result=kit.summarize(plan,data,row['base'],row['test'],list('abc'),10000,42791)
                    same(row['gain'],result['saved_hp'])
                    for k,v in zip(['lo','hi'],result['ci95_given_weights']):same(row[k],v)
                    for s in 'abc':same(row[s],result['by_seed'][s])
                    for k,v in zip(['better','tied','worse'],result['better_tied_worse']):same(row[k],v)
                    if row['without']:same(row['without'],result['drop_largest_positive'])
                    else:assert result['drop_largest_positive'] is None
                    same(row['min'],result['worst_donor_gain'])
                    metrics['contrasts']+=1
    seen=set()
    native=table('NATIVE')
    for q in native:
        key=q['wave'],q['rank'],q['arm']
        assert key not in seen
        seen.add(key)
        metrics['native']+=1
    assert {(r['rank'],a) for r in roster if r['group']=='physical' for a in ['mu','G1','B8a','Randa','Focusa','G3a','r','P']}=={(i,a) for w,i,a in seen if w=='results'}
    for r in table('NATIVE_AVG'):
        batch=[v for v in native if (v['room'],v['arm'])==(r['room'],r['arm'])]
        first=[v for v in batch if v['wave']=='results']
        for k in ['paid','wall','cpu','drink']:same(r[k],fmean(float(v[k]) for v in first))
        same(r['death'],sum(int(v['death']) for v in first))
        same(r['max_ratio'],max(float(v['ratio']) for v in batch))
    assert metrics['unique_battles']==144224
    for row in table('NATIVE_PAIRS'):
        controls={}
        for a in (row['base'],row['test']):
            controls[a]={v['donor']:float(v['paid']) for v in native if v['room']==row['room'] and v['arm']==a and v['wave']=='results'}
        u,v=controls.values()
        assert u.keys()==v.keys()
        same(row['gain'],fmean(u[k]-v[k] for k in u))
        metrics['physical_pairs']+=1
    for row in table('COSTS'):
        name=row['policy']
        part=[v for v in table('COLLECTION') if v['label'].startswith(name+'-')]
        for k in ['menus','rows','cuts','masked']:same(row[k],sum(int(v[k]) for v in part))
        same(row['extra_cpu'],sum(float(v['cpu']) for v in part))
        same(row['cpu'],float(row['base_cpu'])+float(row['extra_cpu']))
        metrics['acquisitions']+=1
    assert len({r['sha256'] for r in table('WEIGHTS')})==30
    for row in table('QUALITY'):
        if row['model'] not in ['G1','Focusa','B8a','Randa','Samea']:continue
        batch=[v for v in table('TUNE_CASES') if v['model']==row['model']]
        same(row['regret'],fmean(float(v['regret']) for v in batch))
        same(row['over5'],fmean(float(v['regret'])>5 for v in batch))
    return dict(metrics)
if __name__=='__main__':print(check(*sys.argv[1:]))
