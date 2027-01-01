"""Independent stdlib check of post-lock descriptive studies, not an engine.
Use realized prices only. No imports of the assignment or analysis procedures."""
from itertools import combinations,permutations
from pathlib import Path
from statistics import fmean,stdev
from collections import Counter
import csv,json,gzip,math
R=Path(__file__).resolve().parents[2]
D=R/'docs/combat-frontier-7'
H=R.parent/'sts2-assets/experiment-logs'/D.name/'run01'
W=R.parent/D.name
def read(p):
    if p.suffix=='.gz':
        with gzip.open(p,'rt',encoding='utf-8')as f:return json.load(f)
    return json.loads(p.read_bytes())
def rows(k):
    with (D/(k+'.csv')).open(encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f))
def close(a,b):assert math.isclose(float(a),float(b),rel_tol=1e-12,abs_tol=1e-9),(a,b)
def action():
    selected=read(H/'postPairs.json')['rows']
    prices=rows('FIRST_ACTION')
    original=rows('ORIGINAL_ACTION')
    samples=0
    for r,q,o in zip(selected,prices,original,strict=True):
        i=r['index'];assert r['tags']==[q['baseline'],q['arm']]
        assert r['id']==q['id']==o['id']and i==int(q['index'])==int(o['index'])
        data=read(W/'postPrice'/f'{i:04}.gz')
        assert data['o']==r and len(data['samples'])==int(q['n'])==48
        assert len({p[0]['key']for p in data['samples']})==48
        gains=[];flips=[]
        for pair in data['samples']:
            a,b=sorted(pair,key=lambda t:t['a'])
            assert a['key']==b['key']and a['a']==0 and b['a']==1
            assert all(int(bool(t['win']))==int(t['hp']>0)for t in (a,b))
            gains.append(b['hp']-a['hp']);flips.append(int(b['win'])-int(a['win']))
            samples+=2
        close(q['gap'],fmean(gains));close(q['stderr'],stdev(gains)/math.sqrt(len(gains)))
        close(q['win'],fmean(flips));close(q['seconds'],data['elapsed']*1e-9)
        assert int(q['delta'])==r['realized']==int(o['after'])-int(o['before'])
        assert int(o['newIfReset'])-int(o['oldIfReset'])==int(o['firstGap'])
    return samples
def hand():
    data=read(W/'supplyAfter.gz')
    rows0=rows('CAPACITY')
    deck=('DefendIronclad','FranticEscape','MoltenFist','SwordBoomerang')
    expected=set(permutations(deck,3))
    counts=Counter()
    seen={'T':set(),'Plan':set()}
    for r,q,p in zip(rows0,data['rows'],data['receipts'],strict=True):
        mode=p['m'];assert q=={k:int(v)if k in ['raw','two','three','both','keyIndex','lethal','dealt']or k=='hp'and v else v for k,v in r.items()}
        assert mode==q['mode']
        start=p['states'][1]['board']
        assert start['hp']==10 and start['energy']==3 and start['enemies'][0]['hp']==71
        hand=start['hand'];names=[c['kind']for c in hand]
        assert names[:2]==['Dismantle','Anger'if mode=='T'else'PommelStrike']
        assert names[2:]==q['order'].split('.')and set(deck)-set(names)=={q['missing']}
        seen[mode].add(tuple(names[2:]))
        for k in ('raw','two','three','both'):
            values=[]
            for n in range(6):
                for cols in combinations(hand,n):
                    if sum(t['cost']for t in cols)>3:continue
                    def hit(t):
                        if t['card_type']!='Attack':return 0
                        times=2 if t['kind']=='Dismantle'and k in ('two','both')else 3 if t['kind']=='SwordBoomerang'and k in ('three','both')else 1
                        return (t['damage']*3//2)*times
                    values.append(sum(map(hit,cols)))
            assert max(values)==q[k]
        assert bool(q['lethal'])==(q['both']>=71)==bool(p['states'][-1].get('settled'))
        assert q['dealt']==min(q['both'],71)
        counts[mode]+=int(q['lethal'])
    assert all(v==expected for v in seen.values())and len(data['receipts'])==48
    return counts
def loads(row):
    return set(map(int,row.split('.')))if row else set()
def compare(root,line,probe):
    z=root['result7'];prior=z['base'];cur=z['pick']
    active={i for i,v in enumerate(z['prior'])if v is not None}
    assert int(line['n'])==len(active)==int(line['quotes'])
    fired=len(z['steps'])==4
    assert fired==bool(int(line['gate']))
    mandatory={0,prior}
    def charges(q):
        values={i:fmean(x['score']for x in column)for i,column in zip(q['job']['indices'],q['evidence'],strict=True)}
        for v,rep in zip(values.values(),q['values'],strict=True):close(v,rep)
        return values
    c,r=map(charges,z['steps'][:2]);p,t=map(charges,probe['probes'])
    assert p.keys()==t.keys()==active
    scores={i:.15*c[i]+.25*r[i]+.3*p[i]+.3*t[i] for i in active}
    def select(checked):
        ordered=sorted(checked,key=lambda i:(-round(scores[i],5),i))
        x=ordered[0]
        if round(scores[x]-scores[0],5)<=.3:return 0
        return prior if x!=prior and scores[x]-scores[prior]<.35 else x
    assert (select(z['focus'])if fired else prior)==cur
    slates=[set(group)for group in combinations(active,min(3,len(active)))if mandatory<=set(group)]
    results={select(g)for g in slates}
    assert len(slates)==int(line['menus'])
    assert loads(line['sameGate'])==(results if fired else{prior})
    assert loads(line['reachable'])==results|{prior}
    assert int(line['live'])==cur and int(line['base'])==prior
    for col,tag,atag in [('sameGate','fixedGate','fixedFirst'),('reachable','free','first')]:
        valid=loads(line[col])
        assert int(line[tag])==int(len(valid)>1)
        assert int(line[atag])==int(len({root['offer']['words'][k][0]for k in valid})>1)
    return len(slates)
def check():
    samples=action()
    witness=hand()
    print('independent prices',samples,'lethal',witness,flush=True)
    jobs=read(H/'jobs/shadowCheck.json')
    slate={(r['id'],int(r['step'])):r for r in rows('LATITUDE')}
    assert len(slate)==1234
    sizes=Counter()
    for j,(r,b)in enumerate(read(H/'safety.gz')):
        key=r['id'];p=key+'.gz';data=read(W/'final/Plan'/p)['result']['world']
        costs=read(W/jobs['second']/p)
        actual=[x for x in data['search_log']if x['f6'].get('result7',{}).get('reason')in ('contest','hold')]
        for l,v in zip(actual,costs['rows'],strict=True):
            assert l['step']==v['j']
            line=slate[key,l['step']]
            sizes.update(menus=compare(l['f6'],line,v),roots=1)
        if not j%40:print('row',j,sizes,flush=True)
    for r in rows('REACH'):
        q=slate.get((r['id'],int(r['root'])))
        support=loads(r['candidates'])
        for m,h in [('sameGate','canByRank'),('reachable','reachable')]:
            assert int(r[h])==int(bool(q and support&loads(q[m])))
    print('verified',sizes)
if __name__=='__main__':check()
