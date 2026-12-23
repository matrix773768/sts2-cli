"""Independent, label-after-freeze check of one uniform four-option panel. Python 3.10+."""
import argparse, json, math, itertools, statistics
from collections import defaultdict
PAIRS=list(itertools.combinations(range(4),2))
def validate(r):
    assert isinstance(r["root"],str) and r["root"]
    assert r["act"] in (1,2) and r["skip"] in range(4) and r["L"] in range(4)
    assert len(r["y"])==4 and all(v in (0,1) for v in r["y"])
    assert len(r["p"])==4 and all(isinstance(v,(float,int)) and math.isfinite(v) and 0<=v<=1 for v in r["p"])
def avg(xs):
    return statistics.fmean(xs) if xs else None

def metrics(rows):
    assert rows
    assert len({r['root'] for r in rows})==len(rows)
    z=defaultdict(list)
    for r in rows:
        validate(r)
        y,p,L,k=r["y"],r["p"],r["L"],r["skip"]
        cards=[a for a in range(4) if a!=k]
        a=max(range(4),key=p.__getitem__)
        c=max(cards,key=p.__getitem__)
        for key,val in dict(Lwin=y[L],win=y[a],Lskip=L==k,skip=a==k,change=L!=a,
                saved=y[a]>y[L],lost=y[a]<y[L],net=y[a]-y[L],ties=p.count(p[a])>1,
                allskip=y[k],uniform=sum(y)/4,uniform_card=sum(y[i] for i in cards)/3,
                gap=p[c]-p[k],fixed_L_gate=0 if L==k else y[c]-y[L],
                take_best_card=y[c]-y[L]).items():
            z[key].append(val)
        z['when_L_skips' if k==L else 'when_L_picks'].append(y[a]-y[L])
        ranks=defaultdict(list)
        for i,j in PAIRS:
            d=y[i]-y[j]; v=p[i]-p[j]
            z['null_se'].append(d*d); z['se'].append((v-d)**2)
            if d:
                score=.5 if v==0 else float(d*v>0)
                ranks['all'].append(score)
                ranks['skip' if k in (i,j) else 'card'].append(score)
        for key,values in ranks.items():z['rank_'+key].append(avg(values))
    out={'n':len(rows),'rmse0':math.sqrt(avg(z['null_se'])),'rmse':math.sqrt(avg(z['se'])),
         'discordant_pairs':sum(z['null_se']),'mean_gap':avg(z['gap'])}
    for k in ('all','card','skip'):
        xs=z['rank_'+k]
        out['rank_'+k]=avg(xs);out['n_'+k]=len(xs)
    for k in ('Lwin','win','Lskip','skip','change','saved','lost','net','ties','allskip',
              'uniform','uniform_card','fixed_L_gate','take_best_card','when_L_skips','when_L_picks'):
        out[k]=sum(z[k])
    assert out['net']==out['saved']-out['lost']==out['when_L_picks']+out['when_L_skips']
    return out

def compare(rows,check=False):
    by=defaultdict(list); truth={}; results={}
    for r in rows:
        validate(r)
        key=r['root']; ref=[r[m] for m in ('L','skip','act','y')]
        assert truth.setdefault(key,ref)==ref
        by[r['model']].append(r)
    assert by
    for name,items in by.items():
        assert {r['root'] for r in items}==set(truth)
        m=metrics(items)
        if check:
            assert [m[k] for k in ('n','Lwin','Lskip','n_all','discordant_pairs')]==[592,228,78,259,859]
            assert sum(r['act']==1 for r in items)==388
        results[name]={'both':m}
        for a in (1,2):
            subset=[r for r in items if r['act']==a]
            if subset:results[name]['act'+str(a)]=metrics(subset)
    return results
if __name__=='__main__':
    if not __debug__:raise SystemExit("Do not disable validation with -O")
    cli=argparse.ArgumentParser()
    cli.add_argument('file');cli.add_argument('--full592',action='store_true')
    args=cli.parse_args()
    with open(args.file,encoding='utf-8-sig') as f:
        print(json.dumps(compare([json.loads(s) for s in f if s.strip()],args.full592),indent=2,allow_nan=False,ensure_ascii=False))
