"""Read-only light-package check using only Python 3.10+ standard library."""
from pathlib import Path
import csv,json,hashlib,collections,statistics,math
from fractions import Fraction as F
R=Path(__file__).resolve().parents[2]
D=R/'docs/combat-optimal-4'
def table(k):
    with (D/(k+'.csv')).open(encoding='utf8',newline='')as f:return list(csv.DictReader(f))
def mean(v):return sum(v,F(0))/len(v)
def key(r):return int(r['i']),int(r['a'])
def hi(x):return math.inf if x=='inf'else F(x)
def close(x,y):return abs(float(x)-float(y))<1e-8
def check():
    assert __debug__
    if (D/'SHA256SUMS.txt').exists():
        for line in (D/'SHA256SUMS.txt').read_text('utf8').splitlines():
            h,p=line.split('  ',1)
            f=(R/p).resolve();assert R in f.parents and hashlib.sha256(f.read_bytes()).hexdigest()==h,p
    lock=json.loads((D/'LOCK.json').read_bytes())['confirmation_lock']
    survey=table('SURVEY')
    assert len(survey)==44 and len({r['encounter_id']for r in survey})==22
    for i in range(22):
        vs=[r for r in table('ROSTER')if int(r['i'])==i]
        assert sum(F(r['roster_prob'])for r in vs)==1
        e=[r for r in survey if int(r['i'])==i]
        assert len(e)==2 and all(int(r['legal_entries'])==sum(int(v['ordered_hp'])for v in vs)for r in e)
    rows=table('ROOTS');v={};counts=collections.Counter()
    matrix=table('MATRIX')
    for r in matrix:
        i,a=key(r);rr=[x for x in rows if key(x)==(i,a)]
        assert len(rr)==int(r['n'])==len({x['root']for x in rr})=={0:1,4:1,7:20,19:12}[i]
        assert all(F(x['weight'])==F(1,len(rr))for x in rr)
        l=mean([F(x['lower'])for x in rr]);u=mean([hi(x['upper'])for x in rr])
        assert (l,u)==(F(r['L']),hi(r['U']))and l<=u
        if l==u:
            assert all(x['lower']==x['upper'] and x['reader']and x['graph']and x['digest']and x['status']=='EXACT'for x in rr)
            assert r['status']=='EXACT'
        v[i,a]=(l,u);counts[r['status']]+=1
    assert len(v)==len(matrix)and len(rows)==sum(int(r['n'])for r in matrix)
    assert {(i,a)for i,a in v if a<28}==set(map(tuple,lock['matrix']['L+']))
    curves=collections.defaultdict(list)
    for y in table('DEPTH'):curves[key(y)].append(y)
    for q,z in curves.items():
        l=u0=wall=0;u=math.inf
        for y in z:
            assert l<=F(y['L'])<=hi(y['U'])<=u
            l,u=F(y['L']),hi(y['U'])
            assert hi(y['worst'])>=u-l and int(y['t'])>=u0
            wall+=float(y['wall_s']);u0=int(y['t'])
            assert close(wall,y['total_wall_s'])
        assert v[q]==(l,u)
    for y in table('PRECISION'):
        if y['root']not in ['weighted','worst']:continue
        eps=F({'E1':1,'E2':'1/2','E3':'1/10','E4':'1/100','EXACT':0}[y['threshold']])
        k='width'if y['root']=='weighted'else 'worst'
        first=next((p for p in curves[key(y)]if hi(p[k])<=eps),None)
        if first:assert y['t']==first['t']and y['wall_s']==first['total_wall_s']
        else:assert not y['t']
    for y in table('MARGINAL'):
        i=int(y['i']);l,u=v[i,int(y['have'])];a,b=v[i,int(y['after'])]
        assert (F(y['m_L']),F(y['m_U']))==(l-b,u-a)
    for y in table('INTERACTION'):
        i,j=key(y);k=int(y['b']);l0,u0=v[i,0];l,u=v[i,int(y['ab'])]
        assert F(y['interaction_L'])==v[i,j][0]+v[i,k][0]-u0-u
        assert F(y['interaction_U'])==v[i,j][1]+v[i,k][1]-l0-l
    acts=collections.defaultdict(list)
    for r in table('ACTION'):acts[r['i'],r['a'],r['s'],r['t']].append(r)
    for items in acts.values():
        L=min(F(x['lower'])for x in items);U=min(hi(x['upper'])for x in items);z=items[0]
        assert (L,U)==(F(z['L']),hi(z['U']))and U-L==hi(z['epsV'])
        if U==math.inf:continue
        [x]=[x for x in items if x['chosen']=='1'];assert F(x['upper'])==U
        assert max(0,U-min((F(y['lower'])for y in items if y is not x),default=U))==F(x['epsA'])
    online=table('ONLINE');assert len(online)==184
    for r in table('TIMING'):
        group=[x for x in online if x['level']==r['level']and r['i']in ('all',x['i'])]
        times=sorted(float(x['wall_ms'])for x in group)
        assert len(times)==int(r['count'])and close(statistics.median(times),r['median_ms'])and close(times[math.ceil(.95*len(times))-1],r['p95_ms'])
        assert sum(int(x['fallback'])for x in group)==int(r['fallback'])
    traces=table('NATIVE');assert len(traces)==1960
    for x in table('POLICY'):
        g=[r for r in traces if key(r)==key(x)and x['arm']==r['arm']]
        assert int(x['masters'])==len(g)==len({r['s']for r in g})
        assert close(x['mean'],mean([int(r['loss'])for r in g])) and int(x['deaths'])==sum(r['win']=='0'for r in g)
    dec=table('DECISIONS');parts=table('PARTS')
    for x in dec:
        g=[r for r in parts if key(r)==key(x)and r['arm']==x['arm']]
        assert sum(int(r['count'])for r in g)==int(x['segments'])
        assert close(sum(F(r['total_L'])for r in g)/int(x['n']),x['path_gap_L'])
    print('light only',dict(counts),'entries',len(rows),'checkpoints',sum(map(len,curves.values())),'online',len(acts),'native',len(traces))
if __name__=='__main__':check()
