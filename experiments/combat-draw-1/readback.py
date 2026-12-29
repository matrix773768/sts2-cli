"""Only read saved evidence. No calls to the Rust searcher or solver."""
from lock import *
from fractions import Fraction as F
from copy import deepcopy
import trace9
def toy():
    sys.path.insert(0,str(OUT/'kit/reference'))
    import verify_reference as ref
    rows=ref.distributions();t,tot,optim=ref.oracle(rows)
    lines=(OUT/'micro/answers.txt').read_text().splitlines()
    saw=set();n=0;examples=[]
    cache={(h,x):(a,b)for x,h,a,b in optim}
    for s in lines:
        k,x,f,m,b,y,r=s.split();h=tuple(map(int,k));x=int(x)
        assert (h,x)not in saw;saw.add((h,x))
        price,c=cache[h,x]
        assert (int(f),int(m),int(b),int(y))==(ref.number(ref.POOL,h),ref.DEN2,price,t[h][x])
        assert {tuple(map(int,z.split('/')))for z in r.split('|')}==c
        n+=len(c)
    assert saw==set(cache)
    assert tot[36][1]==tot[30][1] and tot[36][2]-tot[30][2]>2*ref.DEN
    h1,h2=(2,0,0,0,1,1,1),(2,0,0,0,2,1,0)
    def pareto(h):
        m={(d,max(0,12-g))for d,g in ref.actions(h)}
        return sorted(v for v in m if not any(u!=v and u[0]>=v[0] and u[1]<=v[1]for u in m))
    assert pareto(h1)==pareto(h2) and cache[h1,36][1]!=cache[h2,36][1]
    last={j:(max(d for d,g in ref.actions(j)),max(0,16-max(g for d,g in ref.actions(j)))) for j in rows}
    def peek(h):
        legal=cache[h,36][0]
        clair=sum(w*min(0 if d>=36 else max(0,12-g)+(last[j][1] if last[j][0]<36-d else 0)for d,g in ref.actions(h))for j,w in rows[h].items())
        return [legal,clair]
    counter=next((h,peek(h))for h in [h1,h2,*rows]if peek(h)[0]>peek(h)[1])
    # Universally usable empty set and at least one different recipe overlap.
    overlap=sum(1 for h in rows if h[0] and h[3]);assert overlap
    bad_mass=sum(ref.number(ref.POOL,h)for h in rows for _ in range(1+(h[0]>0)))
    assert bad_mass>ref.DEN1
    return dict(states=len(lines),opts=n,mass=ref.DEN2,root1=tot[36][1],left=tot[36][2],right=tot[30][2],
        den=ref.DEN,delta=float(F(tot[36][2]-tot[30][2],ref.DEN)-2),front=pareto(h1),bad_merge=[cache[h,36][0]for h in (h1,h2)],
        bad_mass=bad_mass,peek=counter)
def exact():
    stats=Counter();summary=[]
    for row in table(DOC/'TRUTH.csv'):
        f=get('truth/'+row['case']+'.gz');data=f['data']
        a=int(row['a']);deck=[5,4,1,1,0,0,0,0,0,0]
        if a:deck[3+a]+=1
        for horizon,v in data.items():
            acc=F(0);m=0
            for z in v['hands']:
                moves=z['actions'];stats['options']+=len(moves)
                counts=[z['hand'].count(k)for k in 'SDBCHIPRFV']
                assert sum(counts)==5
                w=math.prod(math.comb(n,j) for n,j in zip(deck,counts))
                assert w==z['n']
                assert len(moves)==len(set(x[0]for x in moves))
                assert min(F(x[2])for x in moves)==F(z['lower'])
                highs=[F(x[3])for x in moves if x[3]!='inf']
                assert (str(min(highs))if highs else 'inf')==z['upper']
                acc+=F(z['lower'])*w;m+=w;stats['hands']+=1
            assert m==math.comb(sum(deck),5)==v['den'] and acc/m==F(v['root'][0])
            if horizon==row['t']:assert F(v['root'][0])==F(v['root'][1])==F(row['truth'])
        first=f['first']
        def loss(k):return float(sum(F(r[k])*r['n']/r['den']for r in first))
        summary.append(dict(case=row['case'],lo=loss('lo1'),hi=loss('hi1'),closed=sum(r['lo1']==r['hi1']for r in first),
              wrong=sum(r['n']for r in first if F(r['lo1'])>0),den=first[0]['den']))
    export('SHORT.csv',summary)
    return stats
def online():
    n=Counter();test=[];seen=set()
    for r,q in roots('confirm'):
        f=get('held/'+r['key']+'.gz')
        s=f['arms']['deep']['s']
        if r['cell']not in seen and any(a[6]for v in s['trace']for a in v[5]):
            test+=trace9.inject(s);seen.add(r['cell'])
        if not n['tree']:
            x=deepcopy(s)
            a=next(a for v in x['trace']for i,a in enumerate(v[5])if i!=v[4]and a[5]);a[5].append(a[5][0])
            try:trace9.treeproof(x)
            except AssertionError:test.append('duplicate-losing-edge')
            else:raise AssertionError('invalid duplicate')
        for key in ('archive','fast','deep','suffix','shared'):
            y=f['arms'][key]['s']
            for v in y['trace']:
                best=0
                for i,z in enumerate(v[5]):
                    if z[3]+1e-9<v[5][best][3]:best=i
                assert best==v[4]
                n['nodes']+=1
                n['ties']+=sum(abs(z[3]-v[5][best][3])<=1e-9 for z in v[5])>1
            n['tree']+=1
        assert f['arms']['archive']['s']['trace']==f['arms']['shared']['s']['trace']
        n['invalidations']+=f['arms']['shared']['s']['reuse'][0][25]
    assert len(seen)==8 and n['invalidations']>0
    return dict(metrics=n,injected=Counter(test))
if __name__=='__main__':
    d=dict(lock=locked(),toy=toy(),exact=exact(),online=online())
    info(d);save('readback.json',d)
