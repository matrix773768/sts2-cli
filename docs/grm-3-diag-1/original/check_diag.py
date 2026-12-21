"""GRM-3-DIAG-1 reference tools. No external dependencies. Python 3.10+."""
from pathlib import Path
from collections import defaultdict
from statistics import fmean
from itertools import product
import csv,json,math,sys

def read(path):
    with Path(path).open(encoding="utf-8-sig",newline="") as f:
        yield from csv.DictReader(f)

def need(cond,reason):
    if not cond:
        raise ValueError(reason)

def close(a,b):
    need(math.isclose(a,b,rel_tol=0,abs_tol=1e-7),(a,b))

def parent(path):
    src=Path(path)
    if (src/'tables').is_dir():src=src/'tables'
    rows=list(read(src/'mode_transfer.csv'))
    seen=set()
    for r in rows:
        key=tuple(r[x] for x in ('stage','arm','name','form'))
        need(key not in seen,'duplicate mode row')
        seen.add(key)
    need(len(seen)==272,'mode table shape')
    print('stage arm seen_hits/224 unseen_hits/14 mean_p_unseen')
    for stage,arm in product(('single','K4','K16','K64'),('G','A16')):
        s=[r for r in rows if (r['stage'],r['arm'])==(stage,arm)]
        t=[r for r in s if r['K_seen']=='1']
        u=[r for r in s if r['K_seen']=='0']
        need(len(s)==34 and len(t)==32 and len(u)==2 and
             all(r['name']=='Conflagration' for r in u) and
             all(int(r['n'])==7 for r in s),'mode support drift')
        print(stage,arm,sum(int(r['hits']) for r in t),sum(int(r['hits']) for r in u),
              '%.9f'%fmean(float(r['avg_p']) for r in u))
    pairs=list(read(src/'primary_pairs.csv'))
    need(len({r['pair'] for r in pairs})==len(pairs)==20,'Z pair count')
    def macro(x):
        return fmean(fmean(float(r['gain']) for r in x if r['family']==fam)
                     for fam in ('S','F','A','D'))
    rest=[r for r in pairs if 'Conflagration' not in r['pair']]
    need(len(rest)==19,'wrong excluded pair')
    gain=macro(pairs)
    t=[r for r in read(src/'L3_seed.csv') if r['stage']=='K' and r['panel']=='Z' and r['width']=='64']
    v={(r['arm'],r['seed'],int(r['dose'])):float(r['error']) for r in t}
    seeds=sorted({r['seed'] for r in t})
    need(len(v)==len(t)==42 and len(seeds)==7,'incomplete parent')
    check=fmean(v['G',s,k]-v['A16',s,k] for s,k in product(seeds,(4,16,64)))
    close(gain,check)
    close(gain,-0.08897550962903605)
    print('Z G-A by pair, by seed, and after exclusion (family weights retained)')
    print(gain,check,macro(rest))

def score(plan,rows):
    # Real Z only. The locked list is supplied separately from the predictions.
    roots={}
    for g in plan['groups']:
        p=(str(g['family']),str(g['pair']))
        ids=list(map(str,g['roots']))
        need(p not in roots and ids and len(ids)==len(set(ids)),'duplicate pair/root')
        roots[p]=set(ids)
    seeds=list(map(str,plan['seeds']))
    need(roots and seeds and len(seeds)==len(set(seeds)),'empty or duplicate seeds')
    names=plan.get('methods','ABCD')
    need(names in ('ABC','ABCD'),'methods must be ABC or ABCD')
    truth={};errors={}
    for r in rows:
        f,p,i,s,m=[str(r[x]) for x in ('family','pair','root','seed','method')]
        need(i in roots.get((f,p),set()) and s in seeds and m in tuple(names),'identity')
        off,on,h0,h1=(float(r[x]) for x in ('off','on','pred_off','pred_on'))
        err=abs((h1-h0)-(on-off))
        need(all(map(math.isfinite,(off,on,h0,h1,err))),'nonfinite')
        need(truth.setdefault((f,p,i),(off,on))==(off,on),'truth drift')
        idx=(f,p,i,s,m)
        need(idx not in errors,'duplicate prediction')
        errors[idx]=err
    need(len(errors)==sum(map(len,roots.values()))*len(seeds)*len(names),'missing rows')
    result={}
    for m in names:
        fam=defaultdict(list)
        for (f,p),ids in roots.items():
            fam[f].append(fmean(errors[f,p,i,s,m] for i,s in product(sorted(ids),seeds)))
        result[m]=fmean(fmean(v) for v in fam.values())
    return {**result,'A-B':result['A']-result['B'],'B-C':result['B']-result['C'],
            'A-C':result['A']-result['C'],'B-D':result['B']-result['D'] if 'D' in names else None}

def selftest():
    plan={'seeds':[1,2],'groups':[]};rows=[]
    for f,p,n,e in [('S','u',1,0),('S','v',3,4),('F','w',2,6)]:
        plan['groups'].append(dict(family=f,pair=p,roots=list(range(n))))
        for i,s,m in product(range(n),plan['seeds'],'ABCD'):
            x={'A':e,'B':2,'C':1,'D':3}[m]
            rows.append(dict(family=f,pair=p,root=i,seed=s,method=m,off=5,on=4+i,
                             pred_off=30,pred_on=29+i+x))
    got=score(plan,reversed(rows))
    need(got=={'A':4,'B':2,'C':1,'D':3,'A-B':2,'B-C':1,'A-C':3,'B-D':-1},'wrong score')
    abc=score(dict(plan,methods='ABC'),(r for r in rows if r['method']!='D'))
    need(abc['A-C']==3 and abc['B-D'] is None,'ABC only')
    for bad in [rows[:-1],rows+rows[:1],[r for r in rows if r['family']!='F'],
                [dict(rows[0],on=11)]+rows[1:],[dict(rows[0],pred_on='nan')]+rows[1:]]:
        try:score(plan,bad)
        except ValueError:continue
        raise RuntimeError('invalid data passed')
    print('PASS synthetic score and negative tests')

if __name__=='__main__':
    selftest()
    if len(sys.argv)==2:parent(sys.argv[1])
    elif len(sys.argv)==3:
        print(json.dumps(score(json.loads(Path(sys.argv[1]).read_text(encoding='utf-8-sig')),
                               read(sys.argv[2])),indent=2))
    elif len(sys.argv)!=1:raise SystemExit('check_diag.py [parent_dir | primary.json scores.csv]')
