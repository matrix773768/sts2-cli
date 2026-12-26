"""Read evidence and recompute result tables. Standard library, no solver or policy imports."""
import csv,json,gzip,hashlib,itertools
from fractions import Fraction as F
from pathlib import Path
from collections import Counter,defaultdict
H=Path(__file__).resolve().parent
R=H.parents[1];D=R/'docs/combat-math-5';W=R.parent
Z=W/'sts2-assets/experiment-logs/combat-math-5/run01'
Z4=Z.parents[1]/'combat-math-4/run01'
Z3=Z.parents[1]/'combat-math-3/run01'
def read(p):
    f=gzip.open if p.suffix=='.gz'else open
    with f(p,'rb')as b:return json.load(b)
def sha(p):
    h=hashlib.sha256()
    with p.open('rb')as f:
        for a in iter(lambda:f.read(262144),b''):h.update(a)
    return h.hexdigest()
def rows(n):
    with (D/(n+'.csv')).open(encoding='utf8',newline='')as f:yield from csv.DictReader(f)
def vec(k):return tuple(map(int,k.split()))
def path(x):return ' '.join({1:'S0',2:'S1',3:'B0',4:'B1',5:'D',6:'E',13:'R',14:'L'}[a]for a in x)
def reference(n,a):
    if a=='RB':return read(max((Z/'bounds').glob(n+'-*.gz'),key=lambda k:int(k.stem.split('-')[1])))
    if n=='954464':p=Z4/'proof/fork-954464.gz'
    elif n.startswith(('N','F')):p=Z/f'proof/{n}.gz'
    elif n.startswith('P'):p=Z4/f'proof/{n}.gz'
    else:p=Z3/f'proof/main-{n}.gz'
    ref=read(p);assert ref['lo']==ref['hi']and F(ref['mass'])==0
    return ref
def check():
    assert __debug__
    tally=Counter()
    for n in ('open','lock','nominate'):
        assert sha(Z/(n+'.json'))==sha(D/(n.upper()+'.json'))
        for k,v in read(Z/(n+'.json'))['src'if n!='open'else 'source'].items():assert sha(H/k)==v,k
    for k,v in read(Z/'open.json')['parents'].items():assert sha(W/k)==v
    ids=read(Z/'reserve.gz')['seeds']
    assert len(ids)==16 and len(set(y for _,ys in ids for y in ys))==432
    assert [s for s,_ in ids]==[r['s']for r in read(Z/'open.json')['panel']+read(Z/'nominate.json')['plan']]
    history={z['id']:z for z in csv.DictReader(open(D.parent/'combat-math-4/ROOTS.csv',encoding='utf8'))}
    states={r['id']:r for r in rows('STATES')}
    assert len(states)==32 and len({r['public']for r in states.values()})==32
    moves={r['name']:{path(v['path'])for v in r['candidates']}for r in read(Z/'moves.gz')}
    costs={}
    for z in rows('COSTS'):
        k=z['id'];stage=z['stage'];arm=z['arm']
        row=read(Z/f'{stage}/{k}-{arm}.gz')
        assert row['root']==states[k]['public']and z['path']==path(row['p']['path'])
        for t in ['cold','warm']:
            v=row[t];timing=v['clock'];ns=sorted(v['times']);assert len(ns)==v['n']
            assert ns[len(ns)//2]==v['ns']==int(z[t+'_ns'])
            delta=[b-a for a,b in zip(timing['before'],timing['after'])]
            assert min(delta)>=0 and timing['cpu']==sum(delta[1:4])
        assert not row['p']['fallback']
        costs[stage,k,arm]=z['path'];tally['quotes']+=1
    assert len(costs)==102
    for source in ['ROOTS','PILOT']:
        for r in rows(source):
            n,k,w=r['id'],r['arm'],r['path']
            q=reference(n,r['deck']);assert q['root']==states[n]['public']and w in moves[n]
            u=q.get('scale',1);c,l,h=q['options'][w]
            assert int(r['now'])==c
            assert [F(r[t])*u for t in ('Vlo','Vhi','Qlo','Qhi')]==list(map(F,[q['lo'],q['hi'],l,h]))
            assert float(r['reg_lo'])==float(max(0,F(l)-F(q['hi']))/u)
            assert float(r['reg_hi'])==float((F(h)-F(q['lo']))/u)
            for end,field,idx in [('hi','lo',2),('lo','hi',1)]:
                first=min(F(vals[idx])for p,vals in q['options'].items()if p.split()[0]==w.split()[0])
                assert float(r['first_'+end])==float(max(0,first-F(q[field]))/u)
            if source=='ROOTS'and n in history and k=='C1':
                assert history[n]['C1']==w;tally['history']+=1
            if n.startswith('F'):continue
            phase='pilot'if source=='PILOT'else 'screen'if ('screen',n,k)in costs else 'study'
            assert costs[phase,n,k]==w
    for n in ['954464','P10']:
        r=reference(n,'R');q=read(Z/f'bounds/{n}-12.gz')
        assert r['options'].keys()==q['options'].keys()
        for k,(c,x,y)in r['options'].items():
            cost,l,h=q['options'][k]
            assert cost==c and l<=F(x)*q['scale']<=F(y)*q['scale']<=h
            tally['k8_containment']+=1
    tally['raw_interval_options']=sum(r['n']for r in read(Z/'cross.json'))
    hands={r['id']:r for r in rows('HANDS')}
    opts=defaultdict(list)
    for x in rows('OUTCOMES'):
        cost=int(x['paid']);assert cost==int(x['hit'])+int(x['self_paid'])
        assert x['path'].split().count('L')*3==int(x['self_paid'])
        assert abs(float(x['combined'])-cost-float(x['tail']))<1e-9
        if not x['next']:assert int(x['hit'])==0 and float(x['tail'])==0
        if x['set']=='policy':opts[x['id'],x['criterion']].append(x)
        else:assert x['set']==x['kill']
        tally['outcomes']+=1
    for n,r in hands.items():
        for a,c,b in [('K','instant','paid'),('S','successor','combined')]:
            line=opts[n,a];assert sum(F(z['mass'])for z in line)==1
            if len(line)>1:assert len(set(z['path'].split('R')[0]for z in line))==1
            assert abs(sum(F(z['mass'])*float(z[b])for z in line)-float(r[c]))<1e-9
    for w in rows('WINDOWS'):
        sub=[r for n,r in hands.items()if n.startswith(w['id']+'.')]
        b=vec(w['b']);a=int(sub[0]['deck'])
        pre=b if sum(b)<5 else (0,)*10
        full=[5,4,1,0,0,0,0,1,int(a==12),0]
        pile=b if sum(b)>=5 else tuple(x-y for x,y in zip(full,b))
        pool=[j for j,m in enumerate(pile)for _ in range(m)]
        freq=Counter(tuple(pre[j]+cards.count(j)for j in range(10))for cards in itertools.combinations(pool,5-sum(pre)))
        assert freq=={vec(t['h']):int(t['w'])for t in sub}
        assert sum(freq.values())==int(w['den'])
        for t in sub:assert tuple(x+y-z for x,y,z in zip(pile,pre,vec(t['h'])))==vec(t['b'])
        assert abs(float(w['rest'])+float(w['G0'])-float(w['G']))<1e-9
        for a,c in [('K','instant'),('S','successor')]:
            v=sum(int(t['w'])*float(t[c])for t in sub)/sum(freq.values())
            assert abs(v+(float(w['rest'])if a=='K'else 0)-float(w[a]))<1e-9
        tally.update(windows=1,hands=len(sub),paths=sum(int(t['paths'])for t in sub))
    for j,r in enumerate(rows('PAIRS')):
        y=read(Z/f'pairs/{j}.gz');v=read(Z/f'cold/{j}.gz')
        assert y['pt']==read(Z/'nominate.json')['plan'][j]
        for k in ('C1','K1'):
            assert v[k]['loss']==int(r[k])==sum(e['paid']for e in y['runs'][k]['row']['edges'])
            assert v[k]['init']==r['init']and not v[k]['dead']
        assert int(r['saving'])==int(r['C1'])-int(r['K1'])
        tally.update(pairs=1,saving=int(r['saving']))
    assert tally['history']==17 and tally['pairs']==8
    q=dict(lock=sha(Z/'lock.json'),attribution=tally,physical=read(Z/'physical.json'),
           csv={p.name:sha(p)for p in sorted(D.glob('*.csv'))})
    print(tally)
    return q
if __name__=='__main__':
    q=check()
    with (D/'REVIEW.json').open('x',encoding='utf8',newline='')as f:json.dump(q,f,sort_keys=True,indent=2);f.write('\n')
