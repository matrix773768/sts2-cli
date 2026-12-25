"""STORAGE-3 independent readers. Run from original Windows asset layout. No cleanup."""
from s3book import *
from functools import lru_cache
@lru_cache(3)
def index(tag):
    a=get(PP/'plans'/f'{tag}.json')
    assert a['role']=='dev'
    path=PP/'runs'/tag/'data.gz'
    assert sha(path)==get(PP/'review'/tag/'done.json')['link']
    return a,{(x['arm'],x['seed']):x for x in get(path)}
def stored(batch):
    location=S/'reduce'
    q=location/f'{batch:05d}.gz'
    assert sha(q)==get(q.with_suffix('.json'))['sha']
    yield from stream(q)
def tablecheck(args):
    i,manifest=args
    p=S/'reduce'/f'{i:05d}.json'
    assert sha(p)==manifest
    group=get(p);locations={};totals=Counter()
    for line,(path,dig,coords,meta,payloads) in enumerate(stored(i)):
        tag,arm,seed,ticket,answers=coords
        cfg,base=index(tag);a=base[arm,seed]
        assert a['id']==ticket and cfg['seeds'][ticket]==seed
        assert tag in TAGS and tag not in ('scout','field') and arm!='L'
        assert meta['arm']==arm and meta['code']==a['code'] and meta['config']==a['cfg']
        assert a['ok'] and a['artifact']['hash']==dig
        assert relative(PP/'runs'/tag/a['artifact']['path'])==path
        assert len(payloads)==len(answers)==len(a.get('duels',[a]))
        for x,u,b in zip(payloads,answers,a.get('duels',[a])):
            assert x['verified'] and x['verification']=='FULL' and x['seed']==seed==b['seed']
            assert x['status']==b['status'] and b['ok']
            w=x['world'];z=w['tape'];fs=w['settled']
            assert w['world']==seed and w['steps']==len(z)==b['steps']
            assert hashlib.sha256(orjson.dumps(z)).hexdigest()==b['tape']
            assert w['end']['hp']==b['hp'] and int(w['end']['hp']>0)==b['win']
            assert len(fs)==b['fights']==len(w['ov_fights']) and sum(f['potions']for f in fs)==b['potions']
            assert u==[b[k]for k in ('status','hp','win','potions','steps','tape','fights')]
            for f,v in zip(fs,w['ov_fights']):
                assert (f['enc'],f['room'],f['entry_step'])==(v['enc'],v['room'],v['step'])
                assert f['win']==(f['hp']>0) and all(z[j]==c for j,c,_ in f['actions'])
            for y in w['rows']:
                if 'ov'in y:
                    assert y['action']==z[y['step']] and 0<=y['action']<len(y['menu'])
                    totals['menus']+=1
            totals.update(dict(world_or_battle=1,actions=len(z),fights=len(fs),decisions=len(w['real']),won=int(b['win']),potions=b['potions'],hp=b['hp']))
        locations[path]=[i,line,dig]
    assert list(locations)==group['ok'] and set(group['items'])==set(locations)|{x[0] for x in group['exceptions']}
    return locations,totals,group['exceptions']
def tables(n=3):
    import nbase
    folder=S/'reduce'
    d=get(folder/'done.json')
    assert d['inputs']==sha(S/'possible.gz')
    target={p:t[1]for p,t in get(S/'possible.gz').items()if t[2]=='por'}
    found={};z=Counter();exc=[]
    with ProcessPoolExecutor(int(n)) as pool:
        for j,(m,counts,errors) in enumerate(pool.map(tablecheck,enumerate(d['files']))):
            assert not m.keys() & found.keys()
            found.update(m);z.update(counts);exc.extend(errors)
            if j%50==0:print(j,len(found),nbase.guard()['free'],flush=True)
    assert len(found)==d['n'] and z['world_or_battle']==d['examples']
    assert set(found)==target.keys()-{x[0]for x in exc} and all(target[k]==v[2]for k,v in found.items())
    doc=dict(verified=found,totals=z,exceptions=exc,extraction=sha(folder/'done.json'))
    seal(S/'lookup.gz',doc);print('independent table',len(found),z,len(exc),sha(S/'lookup.gz'))
def compare(tag,cleared):
    d=get(S/(tag+'.json'));assert not d['errors'] and d['scope']==sha(S/'scope.json')
    n=0;size=0;seen=set()
    for (u,p),(v,q)in zip(parts('begin'),parts(tag),strict=True):
        assert u==v
        base={r[0]:r[1:]for r in stream(p)}
        for r in stream(q):
            name=r[0];key=tuple(r[1:3])
            assert name not in cleared and base.pop(name)==r[1:],name
            if key not in seen:size+=r[5];seen.add(key)
            else:assert r[3]>1
            n+=1
        for name,info in base.items():
            assert name not in observed and cleared[name][0][1:]==info,name
            observed.add(name)
    assert observed==set(cleared)
    return n,size
def receipts(stages,check=True):
    ban=guardlist();paid={};info=[]
    before=get(S/'possible.gz')
    for stage in stages:
        loc=S/stage;close=get(loc/'finished.json');f=loc/'plan.gz'
        assert sha(f)==close['plan']
        plan=get(f);started=len(paid)
        for i,h in enumerate(close['receipts']):
            src=loc/f'{i:05d}-intent.gz';dst=loc/f'{i:05d}-receipt.gz'
            assert sha(dst)==h
            b=get(dst);assert b['intent']==sha(src) and not b['unresolved']
            intent=get(src)['data']
            assert intent['i']==i and intent['plan']==sha(f) and intent['items']==plan['batches'][i]
            assert sorted(b['done']+list(map(int,b['skips'])))==list(range(len(intent['items'])))
            assert sum(intent['items'][k][0][5]for k in b['done'])==b['allocated']
            for k in b['done']:
                a,d=intent['items'][k];p=a[0]
                assert p not in paid and p.casefold()not in ban and before[p][:2]==[a,d]
                assert a[1]=='6602bf33'and a[3]==1 and not a[6]&~8224 and a[5]>=a[4]>0
                if check:assert not os.path.lexists(long(root/p))
                paid[p]=[a,d,stage,i]
            info.append([stage,i,len(b['done']),len(b['skips']),b['allocated'],sha(src),h,b['space']])
        assert len(close['receipts'])==len(plan['batches']) and len(paid)-started==close['n'] and sum(x[4]for x in info if x[0]==stage)==close['allocated']
    return paid,info
observed=set()
def delta(*stages):
    observed.clear()
    paid,info=receipts(stages)
    assert paid==get(S/'paid.gz')
    a=get(S/'classification.json')
    n,after=compare('end',paid)
    gross=sum(row[4]for row in info)
    assert a['physical']==after+gross and len(paid)+n==sum(t[0]for t in a['rows'].values())
    data=dict(before=a['physical'],after=after,n=n,files=len(paid),gross=gross,batches=info,
       start=sha(S/'begin.json'),end=sha(S/'end.json'),paid=sha(S/'paid.gz'))
    seal(S/'delta.gz',data)
    print('identities and reconciliation ok',n,len(paid),gross,after,sha(S/'delta.gz'))
if __name__=='__main__':
    assert __debug__
    {'delta':delta,'tables':tables}[sys.argv[1]](*sys.argv[2:])
