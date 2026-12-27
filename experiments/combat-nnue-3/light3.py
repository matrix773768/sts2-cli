"""Standalone standard-library audit of the per-condition light tables.
Pass a tables directory or use the neighboring docs/combat-nnue-3.
Rebuild plan and results from separate sources, then run the supplied tool."""
import csv, math, sys, tempfile
from pathlib import Path
from statistics import fmean
from collections import defaultdict,Counter
import paired_nnue3 as kit

def check(root=None):
    d=Path(root) if root else Path(__file__).resolve().parents[2]/'docs/combat-nnue-3'
    def table(name):
        with (d/(name+'.csv')).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
    def same(x,y):assert math.isclose(float(x),float(y),abs_tol=1e-8),(x,y)
    roster=table('ROSTER')
    assert len(roster)==len(set(x['donor'] for x in roster))==len(set(x['rank'] for x in roster))==176
    assert not {'5786','24978','24986'}.intersection(x['rank'] for x in roster)
    rows=table('PAID');panels=table('PAIRED');summary=table('AVERAGES')
    metrics=Counter()
    assert len(rows)==176*16+28*8
    mapping={}
    for row in rows:
        assert not row['unfinished']
        j=row['entry'],row['condition']
        if row['group']=='H':
            assert all(row[k]==mapping[j][k] for k in ['mu','G1']+[a+s for a in ('F2','G2','F3','G3') for s in 'abc'])
        else:
            assert j not in mapping
            mapping[j]=row
    with tempfile.TemporaryDirectory() as folder:
        for group in ['L','R','H']:
            for room in ('Normal','Weak'):
                subset=[r for r in roster if r['room']==room and (r['field']=='1' if group=='H' else r['group']==group)]
                def relevant(v):return v['room']==room and v['group']==group
                p=Path(folder)/'plan.csv';t=Path(folder)/'actual.csv'
                with p.open('w',newline='') as f:
                    w=csv.writer(f);w.writerow(kit.KEY)
                    for r in subset:
                        for i in range(8 if group=='H' else 16):w.writerow([r['donor'],r['rank'],i])
                arms=['mu','G1','F2','G2','F3','G3']+(['T','TG','fast'] if group=='H' else [])
                with t.open('w',newline='') as f:
                    w=csv.writer(f);w.writerow((*kit.KEY,'arm','seed','paid','status'))
                    for r in filter(relevant,rows):
                        for a in arms:
                            for s in ('abc' if a in ['F2','G2','F3','G3'] else '*'):
                                w.writerow([*(r[k] for k in kit.KEY),a,s,r[a if s=='*' else a+s],'ok'])
                                if group!='H' or a in ('T','TG','fast'):metrics['unique_battles']+=1
                plan,data=kit.read(p,t,set(arms),list('abc'))
                for row in filter(relevant,summary):
                    name=row['arm']
                    if name in arms:
                        points=[v for (m,s),z in data.items() if m==name for v in z.values()]
                    else:points=list(data[name[:-1],name[-1]].values())
                    assert len(points)==int(row['runs'])
                    same(row['paid'],fmean(points))
                    metrics['means']+=1
                for row in filter(relevant,panels):
                    result=kit.summarize(plan,data,row['base'],row['test'],list('abc'),10000,32791)
                    same(row['gain'],result['saved_hp'])
                    for k,v in zip(['lo','hi'],result['ci95_given_weights']):same(row[k],v)
                    for s in 'abc':same(row[s],result['by_seed'][s])
                    for k,v in zip(['better','tied','worse'],result['better_tied_worse']):same(row[k],v)
                    if row['without']:same(row['without'],result['drop_largest_positive'])
                    else:assert result['drop_largest_positive'] is None
                    same(row['min'],result['worst_donor_gain'])
                    metrics['contrasts']+=1
    c=defaultdict(list)
    for r in table('EVENTS'):
        k=r['gen'],r['rank']
        if r['actual']:
            same(r['actual'],(float(r['d1'])+float(r['d2']))/2)
            c[k].append(float(r['actual']))
        metrics['changes']+=1
    for r in table('BALANCE'):
        k=r['gen'],r['rank']
        same(r['price'],sum(c[k])/16)
        p,q=('G1','G2a') if k[0]=='2' else ('G2a','G3a')
        same(r['net'],fmean(int(mapping[k[1],str(i)][p])-int(mapping[k[1],str(i)][q]) for i in range(16)))
    seen=set()
    native=table('NATIVE')
    for q in native:
        key=q['wave'],q['rank'],q['arm']
        assert key not in seen
        seen.add(key)
        metrics['native']+=1
    assert {(r['rank'],a) for r in roster if r['native']=='1' for a in ['mu','G1','G2a','G3a','r','P']}=={(i,a) for w,i,a in seen if w=='results'}
    for r in table('NATIVE_AVG'):
        batch=[v for v in native if (v['room'],v['arm'])==(r['room'],r['arm'])]
        first=[v for v in batch if v['wave']=='results']
        for k in ['paid','wall','cpu','drink']:same(r[k],fmean(float(v[k]) for v in first))
        same(r['death'],sum(int(v['death']) for v in first))
        same(r['max_ratio'],max(float(v['ratio']) for v in batch))
    assert metrics['unique_battles']==40096
    return dict(metrics)
if __name__=='__main__':print(check(*sys.argv[1:]))
