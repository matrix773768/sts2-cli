"""Portable closing reader. Python 3.10+ standard library. No producer imports."""
from pathlib import Path
from statistics import fmean,median
from collections import defaultdict,Counter
from functools import lru_cache
from math import isclose,ceil
from hashlib import sha256
import csv,json,random,sys
def equal(u,v):
    assert isclose(float(u),float(v),abs_tol=1e-8,rel_tol=1e-9),(u,v)
def same(v,**fields):
    for k,x in fields.items():
        try:equal(v[k],x)
        except AssertionError as e:raise AssertionError((k,v[k],x))from e
@lru_cache(None)
def draws(n):
    assert n<=255
    key=sha256(f'["cluster","tree-2",{n}]'.encode()).hexdigest()
    r=random.Random(int(key[:15],16))
    return [bytes(r.choices(range(n),k=n))for _ in range(10000)]
def compare(z,u):
    v=[u[k]for k in sorted(u)]
    n=len(v)
    same(z,donors=n,gain=fmean(v),median=median(v),best_gain=max(v),worst_gain=min(v),
            help=sum(x>0 for x in v),hurt=sum(x<0 for x in v),neutral=v.count(0))
    if n>1:equal(z['drop'],(sum(v)-max(v))/(n-1))
    ordered=sorted(sum(v[i]for i in row)/n for row in draws(n))
    same(z,ci025=ordered[249],ci975=ordered[9749])
def index(rows,*fields):
    lookup=defaultdict(list)
    for z in rows:lookup[tuple(z[k]for k in fields)].append(z)
    return lookup
def check(root):
    assert __debug__
    def read(k):
        with (root/(k+'.csv')).open(encoding='utf8',newline='')as f:return list(csv.DictReader(f))
    out={}
    tp=index(read('TRANSFER-PAIRS'),'room','reference','arm')
    for x in read('TRANSFER'):
        rows=tp.pop((x['room'],x['reference'],x['arm']))
        n={'Normal':145,'Weak':33}[x['room']]
        assert n==len(rows)==len({z['donor']for z in rows})
        for z in rows:
            same(z,pairs=32,gain=float(z['a'])-float(z['b']))
            assert int(z['better'])+int(z['worse'])<=32 and 0<=int(z['initial_flip'])<=32
        same(x,inputs=n,pairs=n*32,a=fmean(float(z['a'])for z in rows),b=fmean(float(z['b'])for z in rows),
              worst_pair=min(int(z['worst_pair'])for z in rows),best_pair=max(int(z['best_pair'])for z in rows),
              **{k:sum(int(z[k])for z in rows)for k in ('better','worse','initial_flip')})
        compare(x,{r['donor']:float(r['gain'])for r in rows})
    assert not tp
    out['math_pairs']=len(read('TRANSFER'))
    detail=index(read('PASSAGE-DETAIL'),'room','arm','side')
    for row in read('PASSAGE'):
        z=detail.pop((row['room'],row['arm'],row['side']))
        for q in z:
            assert int(q['sampled'])==0
            equal(sum(float(q[k])for k in ['term','group','pending','fixed']),1)
            assert all(float(q['D'+str(i+1)])<=float(q['D'+str(i)])+1e-7 for i in range(1,8))
            equal(float(q['paid'])+float(q['future']),q['updated'])
        for j in '12345678':
            vals=[float(q['D'+j])for q in z]
            same(row,n=len(z),**{'D'+j:fmean(vals),'median'+j:median(vals),'positive'+j:sum(v>0 for v in vals)})
    assert not detail
    out['depth']=len(read('PASSAGE-DETAIL'))
    ci=0
    for k in ('PHYSICAL','NORTH','SOUTH'):
        v=read(k+'-DETAIL')
        assert not any(r['key']=='44_6' for r in v)
        out[k]=[len(v),sum(int(r['ok'])for r in v)]
        zone=index(v,'room','arm')
        whole={}
        for x in read(k+'-SUMMARY'):
            a,b=x['room'],x['arm']; rows=zone.pop((a,b))
            assert len(set(z['key']for z in rows))==len(rows)
            done={z['key']:z for z in rows if int(z['ok'])}
            whole[a,b]=done
            durations=sorted(float(q['ms'])for q in done.values())
            others=[float(q['repeat_ms'])for q in done.values()if q['repeat_ms']]
            same(x,entered=len(rows),owners=len({q['donor']for q in done.values()}),complete=len(done),
              won=sum(int(q['win'])for q in done.values()),drinks=sum(int(q['drink'])for q in done.values()),ms=fmean(durations),
              max_ms=max(durations),p95_ms=durations[ceil(.95*len(done))-1],median_ms=median(durations),
              trials=len(done)+len(others),incl_repeat_max_ms=max(durations+others))
        assert not zone
        for x in read(k+'-SUMMARY'):
            a=x['room'];z=whole[a,x['arm']];p=whole[a,'P'];rates=[]
            for i in z.keys()&p.keys():
                q=[float(z[i][label])/float(p[i][label])for label in ['ms','repeat_ms'] if z[i][label]and p[i][label]]
                same(z[i],ratio=q[0],maxratio=max(q))
                rates.append(max(q))
            same(x,max_ratio=max(rates),matchedP=len(rates),over20=sum(v>20 for v in rates))
        for x in read(k+'-PAIRS'):
            a=x['room'];m=x['metric']
            l=whole[a,x['left']];r=whole[a,x['right']]
            common=l.keys()&r.keys()
            rows=[(l[i],r[i])for i in common]
            same(x,total_pairs=len(rows),rescued=sum(p['win']<q['win']for p,q in rows),
                 lost=sum(p['win']>q['win']for p,q in rows),both_dead=sum(p['win']==q['win']=='0'for p,q in rows))
            j=m.removeprefix('joint_')
            if j!=m:rows=[(p,q)for p,q in rows if p['win']==q['win']=='1']
            by=defaultdict(list)
            for p,q in rows:
                assert p['donor']==q['donor']
                by[q['donor']].append((float(p[j]),float(q[j])))
            u={k:fmean(s for s,t in pairs)for k,pairs in by.items()}
            v={k:fmean(t for s,t in pairs)for k,pairs in by.items()}
            same(x,pairs=len(rows),a=fmean(u.values()),b=fmean(v.values()))
            sign=-1 if j in ('win','settled')else 1
            compare(x,{key:sign*(u[key]-v[key])for key in u});ci+=1
    out['native_pairs']=ci
    items=read('ADDED')
    assert len(items)==len({x['rank']for x in items})==467
    for r,n,c in [('Normal',268,210),('Weak',199,169)]:
        a=[v for v in items if v['room']==r]
        assert len(a)==n and sum(int(v['completed'])for v in a)==c
        out[r]=[n,c,sum(int(v['win'])for v in a if v['completed']=='1')]
    hard=read('HARD-INVENTORY')
    names=index(hard,'key')
    assert len(names)==189 and ('44_6',)not in names
    assert all(len(z)==2 and {r['arm']for r in z}=={'Leaf','Tree'} for z in names.values())
    out['hard_commands']=sum(int(z['commands'])for z in hard)
    assert out['hard_commands']==9153
    for room in ['Elite','Boss']:
        z=[r for r in hard if r['room']==room]
        out[room]=[len(z)//2]+[sum(int(q['wins'])for q in z if q['arm']==a) for a in ('Tree','Leaf')]
    assert out['Elite']==[125,124,120]and out['Boss']==[64,54,46]
    q=read('NODES-PRICES');ids=index(q,'id')
    assert len(ids)==228 and all(len(v)==2 and {s['tail']for s in v}=={'G1','Tree'}for v in ids.values())
    out['node_x_candidate_x_condition']=sum(int(r['offered'])*int(r['n'])for r in q)
    assert out['node_x_candidate_x_condition']==128384
    return out
if __name__=='__main__':
    folder=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).resolve().parents[2]/'docs/combat-tree-2-night'
    print(json.dumps(check(folder),ensure_ascii=False))
