"""Read-only checks. Standard library only. Does not start native workers."""
from draft6 import Archive,Episode,archive,RESULTS
from pathlib import Path
from statistics import fmean
from itertools import product
from hashlib import sha256
from collections import Counter,defaultdict
from datetime import datetime
import csv,gzip,sys,json,math

BASE=RESULTS.parent
ASSET=BASE.parents[2]/'sts2-assets'
DIR=ASSET/'experiment-logs/outer-replay-6/main'
def digest(path):
    h=sha256()
    with path.open('rb') as f:
        for part in iter(lambda:f.read(1<<20),b''):
            h.update(part)
    return h.hexdigest()

def parse(path):
    return json.loads(gzip.decompress(path.read_bytes()) if path.suffix=='.gz' else path.read_bytes())

def table(name):
    return list(csv.DictReader((RESULTS/name).read_text(encoding='utf-8-sig').splitlines()))

def expect(fn,kind):
    try:
        fn()
    except kind:
        return
    raise AssertionError('negative case admitted')

def eq(x,y):
    assert math.isclose(float(x),float(y),abs_tol=2e-9),(x,y)

def training():
    dataset=Archive()
    train,dev,held=[set(dataset.worlds(k)) for k in ('train','dev','held')]
    assert not (train&dev or dev&held or held&train)
    assert (len(train),len(dev),len(held))==(12,3,8)
    source={u['seed']:u for u in archive('problems.json.gz')}
    alloc=table('allocation.csv')
    assert len(alloc)==36 and len(source)==24 and len(table('menus.csv'))==384
    assert not {r['seed'] for r in alloc if int(r['eligible'])==0}&set(map(str,source))
    for r in alloc:
        if not int(r['eligible']):
            continue
        s=int(r['seed'])
        e=dataset.episode(s)
        u=source[s]
        o=e.observe()
        o['state']['cards'].clear()
        assert e.observe()['state']['cards']
        assert set(o)=={'state','options','step'}
        assert all(set(q)=={'display','stored'} for q in o['options'])
        for bad in (-1,4,True,'skip'):
            expect(lambda:e.step(bad),ValueError)
        assert not e.sequence and e.deck
        assert all(m['options'][3]['stored'] is None and m['skip']==3 for m in u['menus'])
        for j in range(4):
            e.step(3)
        assert e.done and e.observe() is None and e.deck==u['public']['cards']
        expect(lambda:e.step(1),RuntimeError)
        menus=u['menus']
        # Base cards are constant, so only appended cards distinguish decks here.
        ordered=set()
        multisets=set()
        for q in product(range(4),repeat=4):
            suffix=tuple(json.dumps(menus[j]['options'][i]['stored'],sort_keys=True)
                         for j,i in enumerate(q) if i!=3)
            ordered.add(suffix)
            multisets.add(tuple(sorted(suffix)))
        assert (len(ordered),len(multisets))==(int(r['ordered']),int(r['multisets']))
        assert dataset.lookup(s,[0,1,2,3],'unmeasured') is None
    assert all(s in train for s,q,t,z in dataset.training())
    model=archive('models.json.gz')
    assert len(model['warm']['model']['worlds'])==21
    for m in [model['warm']['model'],model['frozen']['V'],model['frozen']['resource'],model['frozen']['Q'],model['dense']['model']]:
        assert not set(m['worlds'])&(dev|held)
    t=archive('pairs.json.gz')['pairs']
    assert len(t)==60 and sum(r['role']=='train' for r in t)==48
    for r in t:
        s=r['seed']
        assert (s in train)==(r['role']=='train') and s not in held
        obs=[dataset.lookup(s,q,'paired')+dataset.lookup(s,q,'repeat') for q in r['options']]
        assert len(obs)==4 and len(r['labels'])==6
        for j,q in enumerate(r['options']):
            assert q[:r['step']]==r['prefix'] and q[r['step']]==j
            assert [[k['enemy'],k['actor'],k['key']] for k in obs[j]]==r['keys']
        for a in r['labels']:
            diff=[int(l['won'])-int(h['won']) for l,h in zip(obs[a['a']],obs[a['b']],strict=True)]
            assert diff==a['observed'] and len(diff)==12
            eq(fmean(diff),a['delta'])
    for r in table('interactions.csv'):
        s=int(r['seed'])
        a,b=int(r['i']),int(r['j'])
        def hits(q):
            return [int(x['won']) for x in dataset.lookup(s,q,'two') if x['enemy']==r['enemy']]
        diff=[i-j-k+l for i,j,k,l in zip(hits([a,b]),hits([a,3]),hits([3,b]),hits([3,3]),strict=True)]
        eq(fmean(diff),r['interaction'])
    return dataset,held

def evaluate(bank,held):
    footprint={}
    calls=Counter()
    streams=[{},{}]
    for prefix in ('','shadow_'):
        obj=archive(prefix+'audit.json.gz')
        assert len(obj['records'])==len(table(prefix+'endpoints.csv'))
        for group in obj['groups']:
            q=Counter()
            for t in obj['records']:
                if t['tag'] in {'training':['paired','repeat','two','interaction'],'held':['confirm'],
                               'selection':['discover','challenge'],'shadow':['shadow']}[group['group']]:
                    q.update(t['counts'])
            # Counter addition omits zero-valued C samples in the shadow aggregate.
            assert all(group.get(k,0)==n for k,n in q.items())
            assert all(q[k]==v for k,v in group.items() if k not in ('group','ref'))
        for t in archive(prefix+'outcomes.json.gz'):
            s,seq,tag=t['seed'],t['seq'],t['tag']
            key=(s,tuple(seq),tag)
            assert key not in footprint
            footprint[key]=t['endpoint']
            sp=t['spec']
            assert sp['domain']=='fixed-glory-1' and sp['sequence']==seq and sp['tag']==tag
            assert sp['engine']=='O96-SF8' and len(t['rows'])==3*sp['n']
            assert (s in held)==(tag in ('discover','challenge','confirm','shadow'))
            for r,k in zip(t['rows'],sp['keys'],strict=True):
                assert k==[r['enemy'],r['k'],r['key'],r['actor']]
                for slot,x in zip(streams,k[2:],strict=True):
                    ident=(s,tag,r['enemy'],r['k'])
                    assert slot.setdefault(x,ident)==ident
                assert 0<=r['z']<=1 and r['paid']==(r['end'] if r['won'] else 0)
                calls[tag]+=1
    assert calls==Counter(two=384,paired=1170,repeat=1170,interaction=288,discover=1206,
                          challenge=336,confirm=2640,shadow=1056)
    reg=archive('submissions.json.gz')
    choices={v['seed']:v for v in reg['entries']}
    assert set(choices)==held
    paired=defaultdict(dict)
    for row in table('scores.csv'):
        seed=int(row['seed'])
        arm=row['arm']
        q=choices[seed]['picks'][arm]
        assert q==json.loads(row['indices'])
        z=bank.lookup(seed,q,'confirm')
        assert len(z)==48 and sum(t['won'] for t in z)==int(row['wins'])
        for code,e in zip(('A','Q','T'),('AEONGLASS_BOSS','QUEEN_BOSS','TEST_SUBJECT_BOSS'),strict=True):
            eq(row[code],fmean(t['won'] for t in z if t['enemy']==e))
        paired[seed][arm]=fmean(t['won'] for t in z)
        eq(row['p'],paired[seed][arm])
    assert all(len(d)==11 for d in paired.values())
    for row in table('summary.csv'):
        eq(row['p'],fmean(d[row['arm']] for d in paired.values()))
    for r in table('contrasts.csv'):
        v={k:d[r['a']]-d[r['b']] for k,d in paired.items()}
        eq(r['delta'],fmean(v.values()))
        eq(r['without'],fmean(q for k,q in v.items() if k!=int(r['max_world'])))
        assert sum(d>0 for d in v.values())==int(r['plus'])
    for s,d in choices.items():
        for a,v in d['arms'].items():
            assert len(v['records'])==10 and len({tuple(r['seq']) for r in v['records']})==10
            def won(q):
                return sum(x['won'] for x in bank.lookup(s,q,'challenge'))
            assert v['chosen']==d['picks'][a]==(v['top'] if won(v['top'])>won(v['init']) else v['init'])
    assert len(table('pre_defense.csv'))==48
    for row in table('pre_defense.csv'):
        z=bank.lookup(int(row['seed']),json.loads(row['seq']),'shadow')
        eq(row['p'],fmean(x['won'] for x in z))
    extra=archive('two_fresh.json.gz')
    assert len(extra['records'])==64
    for t in extra['records']:
        assert t['seed'] in bank.worlds('train') and t['tag']=='two-fresh' and len(t['rows'])==12
        for r in t['rows']:
            for slot,x in zip(streams,[r['key'],r['actor']],strict=True):
                ident=(t['seed'],t['tag'],r['enemy'],r['k'])
                assert slot.setdefault(x,ident)==ident
            calls['two-fresh']+=1
    for v in table('two_fresh.csv'):
        s=int(v['seed'])
        p={q:fmean(r['won'] for r in bank.lookup(s,q,'two-fresh')) for q in product(range(4),repeat=2)}
        eq(v['fresh'],p[tuple(json.loads(v['seq']))])
        eq(v['fresh_history'],p[tuple(json.loads(v['history']))])
        eq(v['fresh_mean'],fmean(p.values()))
    print('synthetic',sum(calls.values()),dict(calls))

def real():
    t=archive('transfer.json.gz')
    assert len(t['runs'])==len(table('transfer.csv'))==12
    for p in t['plan']['panel']:
        a=[r for r in t['runs'] if r['seed']==p['seed']]
        assert len(a)==3 and all(r['verified'] and r['start']==a[0]['start'] and r['action']==p[r['arm']] for r in a)
    assert len(table('transfer_post.csv'))==12 and all(int(x['n'])==16 for x in table('transfer_post.csv'))
    for r in table('protect.csv'):
        assert int(r['stable'])==int(int(r['screen'])>0 and int(r['wins'])>=5)
    hist=archive('retention_rounds.json.gz')
    for size,n,group in zip((3,2,1),(4,16,48),hist,strict=True):
        assert len(group)==len(table('protect.csv'))>0
        assert all(len(v)==size and all(t['n']==n for t in v) for v in group.values())
    assert len(table('old_pairs.csv'))==79
    assert len(table('case.csv'))==10 and len({r['entry'] for r in table('case.csv')})==5

def files():
    index=parse(RESULTS/'manifest.json')
    assert set(index)=={p.relative_to(RESULTS).as_posix() for p in RESULTS.rglob('*') if p.is_file() and p.name!='manifest.json'}
    assert all(digest(RESULTS/k)==v for k,v in index.items())
    assert all(int(q['final'])==0 and not int(q['forced']) for q in table('jobs.csv'))
    print(len(index),'artifact fingerprints OK')

def local(deep):
    seal=parse(DIR/'closed.json')
    assert not seal['active_after'] and seal['manifest']==digest(RESULTS/'manifest.json')
    assert all(digest(BASE/name)==v for name,v in seal['code'].items())
    assert digest(DIR/'inventory.json.gz')==seal['inventory']
    index=parse(DIR/'inventory.json.gz')
    for path,entry in index.items():
        p=DIR/path
        assert p.resolve().is_relative_to(DIR.resolve()) and p.stat().st_size==entry[0]
        if deep:
            assert digest(p)==entry[1],path
    print('local files',len(index),'hashes' if deep else 'sizes')

if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('assertions required')
    if '--pre' not in sys.argv:
        files()
    evaluate(*training())
    real()
    if '--local' in sys.argv or '--deep' in sys.argv:
        local('--deep' in sys.argv)
    print('OK')
