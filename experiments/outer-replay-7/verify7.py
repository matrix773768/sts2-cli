"""Read-only portable replay of the frozen decisions and results. No simulation, fitting or writes."""
import csv,io,zlib,orjson,argparse
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from itertools import product
from statistics import fmean
from inference7 import *
from metrics7 import tabs,fmt,summarize,paired
from chance7 import digest,oracle,rollout

def unpack(path):
    b=path.read_bytes()
    return orjson.loads(zlib.decompress(b,31) if path.suffix=='.gz' else b)
def table(name):
    return unpack(ROOT/(name+'.json.gz'))
def fileid(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):
            h.update(b)
    return h.hexdigest()
def rows(name):
    with (ROOT/(name+'.csv')).open(encoding='utf8',newline='') as f:
        return list(csv.DictReader(f))
def equal(name,items):
    buf=io.StringIO()
    w=csv.DictWriter(buf,fieldnames=list(items[0]),lineterminator='\n')
    w.writeheader()
    for x in items:
        w.writerow({k:fmt(v) for k,v in x.items()})
    assert (ROOT/(name+'.csv')).read_bytes()==buf.getvalue().encode(),name

def register():
    d=table('partition')
    p=d['partition']
    ids=p['canon']+d['extra']['canon']+d['more']['order']
    assert len(ids)==412
    for key in ['canon','seed','low32','master']:
        assert len({v[key] for v in ids})==len(ids)
    sets={k:set(p['order'][k]+p['old'].get(k,[])) for k in p['order']}
    sets['late']={v['seed'] for v in d['extra']['canon']}
    sets['train'].update(v['seed'] for v in d['more']['order'])
    assert len(set.union(*sets.values()))==sum(map(len,sets.values()))
    assert {v['seed'] for v in p['canon']}==set(sum(p['order'].values(),[]))
    raw=rows('sources')
    assert len(raw)==len(set.union(*sets.values()))-len(sets['engineering'])==len({x['seed'] for x in raw})
    for x in raw:assert int(x['seed']) in sets[x['role']]
    return sets

def locked(sets):
    fit=table('training')
    meta=fit['meta']
    f=table('frozen')
    cfg=table('lock')
    assert cfg['arrays']['sha256']==fileid(ROOT/'models.npz') and cfg['unmeasured']
    assert cfg['registry']==digest(meta['atlas'])
    assert f['at']<meta['at']<fit['frozen']<cfg['at']
    for name,h in meta['code'].items():assert fileid(HERE/name)==h
    for arm in ARMS:
        check=min(fit['curve'],key=lambda d:d['dev'][arm]['joint'])
        assert check['step']==fit['best'][arm]['step']
    assert len(cfg['rows'])==610
    assert set(meta['sources'])<=sets['train'] and set(meta['dev_sources'])<=sets['dev']
    problems=table('problems')
    for k,u in problems.items():
        assert u['seed'] in sets[u['role']] and u['id']==k and u['preflight']
    atlas=meta['atlas']
    nets={a:from_archive(a) for a in ARMS}
    tasks=[x['t'] for x in cfg['rows']]
    assert len({digest(t) for t in tasks})==len(tasks)
    result=predict_table(nets,tasks,problems,atlas)
    for v,y in zip(result,cfg['rows'],strict=True):
        assert v['choice']==y['choice'],y['t']
        for a in ARMS:
            np.testing.assert_allclose(v['p'][a],y['p'][a],rtol=2e-5,atol=2e-5)
            assert y['choice'][a]==int(np.argmin(np.asarray(y['p'][a])[:,1]))
    print('model reload OK',len(result),'cells x',len(nets),'models',flush=True)
    return meta,problems,cfg,nets

def validate(block,u,atlas,streams):
    t=block['t']
    assert (t['id'],t['role'],t['seed'])==(u['id'],u['role'],u['seed'])
    e=t['enemy']
    assert atlas[e]['region']==u['region']
    assert len(block['rows'])==len(t['moves'])*t['n']
    for j,(a,k) in enumerate(product(range(len(t['moves'])),range(t['n']))):
        r=block['rows'][j]
        assert (r['a'],r['k'])==(a,k)
        assert r['start']==(u['start']['max'] if t['hp']=='full' else t['hp'])
        assert r['net']==r['start']-r['end'] and r['won']==int(r['end']>0)
        assert r['opened']>0
        cap=u['start']['max']
        if r['end']>cap:
            v=table('cap_increase')[block['payload']+'/'+str(j)]
            assert (v['id'],v['before'],v['hp'])==(u['id'],cap,r['end'])
            cap=v['after']
        assert 0<=r['end']<=cap
        assert r['n']>0 and r['cpu']==r['play']+r['verify']
        if r['z'] is not None:
            assert atlas[e]['known'] and 0<=r['z']<=1 and bool(r['won'])==(r['z']==1)
        else:assert r['stage'] is None
        if e=='TEST_SUBJECT_BOSS':
            assert r['stage'] in (0,1,2,3) and (r['stage']==3)==bool(r['won'])
        ix=['risk7',t['group']+'/'+u['id'],u['seed'],e,k]
        actor=int(digest(ix+['actor'])[:16],16)%2100000000+12345
        key=str(int(digest(ix+['engine'])[:16],16))
        assert (key,actor)==(r['key'],r['actor'])
        for tag in (actor,key):
            assert streams.setdefault(tag,ix)==ix,(tag,ix,streams[tag])
    assert len(block['receipt'])==len(block['payload'])==64

def main_tables(sets,meta,problems,cfg,streams):
    data=table('observations')
    missing=table('incomplete')
    checks=table('audit')
    refs=set()
    expected={digest(x['t']):x for x in cfg['rows']}
    train=meta['names']
    support=Counter()
    counts=Counter()
    encoded=set()
    pos=defaultdict(list)
    hold=[]
    keys=set()
    dev=set()
    for name in train+['dev','probe']+[k for k in data if k not in train+['dev','probe']]:
        blocks=data[name]
        assert {digest(b['t']) for b in blocks}==set(checks[name]['blocks'])
        for b in blocks:
            t=b['t']
            assert t['group']==name and b['receipt'] not in refs
            refs.add(b['receipt'])
            u=problems[t['id']]
            validate(b,u,meta['atlas'],streams)
            assert checks[name]['blocks'][digest(t)]['fights']==len(b['rows'])
            if name in train:
                assert t['role']=='train'
                for m in t['moves']:
                    p=inputs(assemble(u,m),t['hp'])
                    encoded.add(digest(p))
                j=counts['training']
                pos[u['seed']].extend(range(j,j+len(b['rows'])))
                counts['training']+=len(b['rows'])
                support[t['enemy']]+=len(b['rows'])
            elif name=='dev':
                dev.add(u['seed'])
                assert t['role']=='dev'
            elif name=='probe':
                assert t['role']=='train' and t['moves']==[[3]]
            else:
                assert t['role'] in ('held','late')
                z=expected[digest(t)]
                assert len(t['moves'])==4 and t==z['t']
                keys.add(digest(t))
                hold.append(dict(**b,p=z['p'],choice=z['choice']))
            counts[name]+=len(b['rows'])
        assert checks[name]['summary']['fights']==counts[name]
    assert keys.isdisjoint(missing) and keys|set(missing)==set(expected)
    for k,v in missing.items():
        assert digest(v['t'])==k and v['t']==expected[k]['t']
    assert sorted(dev)==meta['dev_sources'] and sorted(pos)==meta['sources']
    assert counts['training']==meta['train'] and counts['dev']==meta['dev']
    assert len(encoded)==meta['builds']
    assert dict(support)=={e:v['support'] for e,v in meta['atlas'].items()}
    p=table('frozen')['train']
    rng=np.random.default_rng(p['draw'])
    ids=rng.integers(0,len(pos),(p['steps'],p['batch']))
    selected=np.empty_like(ids)
    for j,seed in enumerate(sorted(pos)):
        mask=ids==j
        selected[mask]=rng.choice(np.asarray(pos[seed]),mask.sum())
    assert hashlib.sha256(selected.tobytes()).hexdigest()==meta['stream']
    dup=table('duplicates')
    group_order=table('frozen')['priority']
    for k in group_order:
        if k in data:
            omitted=sum(v['t']['n']*len(v['t']['moves']) for v in missing.values() if v['t']['group']==k)
            assert counts[k]+omitted==table('frozen')['n'][k]
    hold.sort(key=lambda b:group_order.index(b['t']['group']))
    report=tabs(hold,set(problems)-set(dup['strict']['bad']))
    for label,exclude in [('resource_overlap',dup['bad']),('intact_root',dup['incomplete'])]:
        report['stats'].extend(dict(x,scope=label) for x in summarize(report['paired'],set(problems)-set(exclude)) if x['scope']=='unique')
    for k,v in report.items():equal(k,v)
    # Recompute the primary estimate without the table routines.
    by=defaultdict(lambda:defaultdict(list))
    for b in hold:
        t=b['t']
        if t['group']!='confirm':continue
        values=[]
        for arm in ['resource','progress']:
            j=b['choice'][arm]
            values.append(fmean(x['start']-x['end'] for x in b['rows'] if x['a']==j))
        by[t['seed']][problems[t['id']]['act']].append(values[0]-values[1])
    point=fmean(fmean(fmean(g) for g in a.values()) for a in by.values())
    row=next(t for t in report['stats'] if (t['group'],t['scope'],t['a'],t['b'])==('confirm','all','progress','resource'))
    assert abs(row['delta']-point)<1.e-9
    print('matching tables',len(refs),'receipts',len(keys),'held, missing',len(missing),'worlds',len(by),'HP',point,flush=True)

def diagnostic(nets,meta,sets,streams):
    raw=table('inheritance')
    sources={u['source']['index']:u for u in raw['plan']['controls']}
    assert all(v['problem']['seed'] in sets['engineering'] for v in sources.values())
    obs=defaultdict(list)
    for item in raw['hp']:
        assert len({(t['key'],t['actor']) for t in item['rows']})==1
        for v in item['rows']:
            u=sources[v['case']]['problem']
            ix=['risk7','hp-only7',u['seed'],'TEST_SUBJECT_BOSS',v['k']]
            for key in (v['actor'],v['key']):
                assert streams.setdefault(key,ix)==ix
            assert v['key']==str(int(digest(ix+['engine'])[:16],16))
            assert v['actor']==int(digest(ix+['actor'])[:16],16)%2100000000+12345
            obs[v['case'],v['start']].append(v)
    ev=Evaluator(nets['progress'],meta['atlas'])
    for r in rows('hp_control'):
        n,h,cap=int(r['case']),int(r['h']),int(r['limit'])
        items=[v for v in obs[n,h] if v['k']<cap]
        assert sorted(v['k'] for v in items)==list(range(cap))
        assert sum(v['won'] for v in items)==int(r['wins'])
        assert abs(fmean(v['net'] for v in items)-float(r['net']))<1.e-8
        e='TEST_SUBJECT_BOSS'
        out=ev.evaluate(sources[n]['problem']['start'],{'hp':h},[e])[e]
        assert abs(out['mean']-float(r['pred_net']))<1.e-3
        assert abs(out['death']-float(r['pred_death']))<1.e-5
    for n in sources:
        blocks=[v for v in raw['chains'] if v['case']==n]
        assert sorted(x['k'] for x in blocks)==list(range(32))
        q=[v for v in blocks if v['filled'] is not None]
        for v in blocks:
            a=v['natural']
            assert a['bouts'][0]['mark']['won']==bool(v['filled'])
            for key in (a['actor'],a['key']):
                ix=[a['tag'],a['seed'],v['k']]
                assert streams.setdefault(key,ix)==ix
        for v in q:
            a,b=v['natural'],v['filled']
            assert a['actor']==b['actor'] and a['key']==b['key']
            assert a['bouts'][0]==b['bouts'][0] and a['moves']==b['moves']
            x,y=a['bouts'][1],b['bouts'][1]
            assert x['before']==y['before'] and dict(x['entry'],hp=y['entry']['hp'])==y['entry']
            assert y['entry']['hp']==y['entry']['max'] and x['mark']['raw']==y['mark']['raw']
        result=next(v for v in rows('queen') if int(v['case'])==n)
        assert len(q)==int(result['queen'])
        assert sum(v['natural']['win'] for v in q)==int(result['natural'])
        assert sum(v['filled']['win'] for v in q)==int(result['filled'])
    print('HP and chain controls',len(raw['hp']),len(raw['chains']),flush=True)

def chance(sets,meta,nets,streams,recompute):
    obj=table('chance')
    pool=obj['pool']['bank']
    train={v['id'] for a in pool.values() for v in a}
    assert train<=sets['train']
    lock=obj['lock']
    assert datetime.fromisoformat(lock['at']).timestamp()<obj['phase']['start']
    replay=oracle(pool,meta['atlas'],nets['progress'])
    results={x['id']:x for x in obj['examples'].values()}
    blocks={v['t']['id']:v for v in obj['data']}
    now=rows('search_pairs')
    for entry in lock['rows']:
        t=entry['t']
        u=results[t['id']]
        assert t['seed'] in sets['held']
        if recompute:
            menus=[[o['stored'] for o in m['options']] for m in u['menus']]
            x=rollout(replay,u['start'],menus,t['enemy'])
            assert x['moves']==entry['record']['moves']
            for depth,first in x['first'].items():
                old=entry['record']['first'][depth]
                assert (first['chosen'],first['calls'],first['donors'])==(old['chosen'],old['calls'],old['donors'])
                np.testing.assert_allclose(first['means'],old['means'],rtol=3e-5,atol=3e-5)
                assert x['rolling'][depth]['actions']==entry['record']['rolling'][depth]['actions']
        if u['id'] not in blocks:
            assert digest(t) in obj['phase']['missing']
            continue
        block=blocks[u['id']]
        validate(block,u,meta['atlas'],streams)
        assert digest(t) in obj['audit']['blocks'] and block['t']==t
        values=np.array([v['net'] for v in block['rows']]).reshape(-1,t['n']).mean(1)
        root=entry['record']['first']['1']['chosen']
        sample=[x for x in now if x['id']==u['id']]
        assert len(sample)==6
        for x in sample:
            ix=t['moves'].index(orjson.loads(x['sequence']))
            assert abs(float(x['net'])-values[ix])<1.e-8 and abs(float(x['gain'])-(values[root]-values[ix]))<1.e-8
    for z in rows('search'):
        obs=[dict(seed=int(v['seed']),act=1,gain=float(v['gain'])) for v in now if v['depth']==z['depth'] and v['mode']==z['mode']]
        measurement=paired(obs,'gain')
        for k in ('delta','lo','hi'):
            assert abs(measurement[k]-float(z[k]))<1.e-8
    print('future controls',len(blocks),'planner rerun',recompute,flush=True)

def pet():
    registry=table('wuppy')
    raw=table('inheritance')
    index={(row['case'],row['k']):row for row in raw['chains'] if row['filled']}
    assert set(index)=={(r['case'],r['k']) for r in registry['rows']} and len(index)==64
    panel=[]
    for row in registry['rows']:
        n,k=row['case'],row['k']
        source=index[n,k]
        for name in ('natural','filled'):
            assert source[name]==row[name]
        for name,arm in zip(('natural','filled'),registry['lock']['arms'],strict=True):
            x,y=row[name],row[arm]
            assert x['key']==y['key'] and x['actor']==y['actor']
            assert x['moves']==y['moves'] and x['bouts'][0]==y['bouts'][0]
            r,t=x['bouts'][1],y['bouts'][1]
            assert r['before']==t['before'] and r['mark']['hp']==t['mark']['hp']
            assert ['Wuppy',0,True] in r['entry']['native_counters'] and ['Wuppy',60,True] in t['entry']['native_counters']
            assert [['Wuppy',60,True] if k=='Wuppy' else [k,v,b] for k,v,b in r['entry']['native_counters']]==t['entry']['native_counters']
            assert ['Wuppy',60,60] in t['mark']['raw']
        for arm in ('natural','filled',*registry['lock']['arms']):
            y=row[arm]['bouts'][1]
            m=y['mark']
            panel.append(dict(case=n,k=k,arm=arm,won=int(m['won']),stage=m['stage'],z=m['z'],
                   prior=y['before']['hp'],opened=m['hp'],end=m['end'],net=y['entry']['hp']-m['end']))
    equal('wuppy_pairs',panel)
    for x in rows('wuppy'):
        trials=[v for v in panel if (x['case']=='all' or str(v['case'])==x['case']) and v['arm']==x['arm']]
        assert int(x['n'])==len(trials) and int(x['won'])==sum(v['won'] for v in trials)
    print('Wuppy 2x2 matched',len(index),flush=True)

def local():
    job=HERE.parents[2]/'sts2-assets/experiment-logs/outer-replay-7/main'
    seal=unpack(job/'closed.json')
    assert seal['active_after']==0 and seal['manifest']==fileid(ROOT/'manifest.json')
    assert seal['inventory']==fileid(job/'inventory.json.gz')
    assert all(fileid(HERE/k)==val for k,val in seal['code'].items())
    catalog=unpack(job/'inventory.json.gz')
    def identical(item):
        k,(n,v)=item
        f=job/k
        assert f.stat().st_size==n and fileid(f)==v,k
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(identical,catalog.items()))
    files={p.relative_to(job).as_posix() for p in job.rglob('*') if p.is_file()}
    assert files==set(catalog)|{'inventory.json.gz','closed.json'}
    data=table('observations')
    data['chance']=table('chance')['data']
    for name,blocks in data.items():
        lock=unpack(job/'phases'/name/'closed.json.gz')
        assert lock['complete'] and len(lock['refs'])==len(blocks)
        for b in blocks:
            t=b['t']
            k=digest(t)
            base=f"samples/{name}/{t['seed']}/{k[:24]}.json"
            assert catalog[base+'.gz'][1]==b['payload']
            assert catalog[base+'.receipt'][1]==b['receipt']==lock['refs'][k]['sha256']
            receipt=unpack(job/(base+'.receipt'))
            assert receipt['config']==b['config'] and t==receipt['t'] and receipt['payload']['sha256']==b['payload']
            for r,v in zip(receipt['rows'],b['rows'],strict=True):
                assert all(r[h]==x for h,x in v.items() if h!='cpu')
    print('local bytes, manifest and receipts OK',len(files),flush=True)

def verify():
    if not __debug__:raise RuntimeError('assertions required')
    p=argparse.ArgumentParser()
    for key in ('pre','deep','planner','model'):
        p.add_argument('--'+key,action='store_true')
    opt=p.parse_args()
    torch.set_num_threads(1)
    if not opt.pre:
        manifest=unpack(ROOT/'manifest.json')
        assert set(manifest)=={p.name for p in ROOT.iterdir() if p.is_file() and p.name!='manifest.json'}
        assert all(fileid(ROOT/k)==v for k,v in manifest.items())
        bill=unpack(ROOT/'cost.json')
        assert bill['max_active_after']==0 and bill['n']==len(rows('jobs'))
    sets=register()
    meta,problems,cfg,nets=locked(sets)
    if opt.model:return
    streams={}
    main_tables(sets,meta,problems,cfg,streams)
    from controls7 import analyze
    for name,values in analyze(ROOT).items():equal(name,values)
    diagnostic(nets,meta,sets,streams)
    pet()
    chance(sets,meta,nets,streams,opt.planner)
    print('distinct engine and actor groups verified',len(streams)//2,flush=True)
    if opt.deep:
        from coverage7 import summarize as inventory
        ordered,totals=inventory()
        assert ordered==table('ordered')
        equal('coverage',totals)
        local()
if __name__=='__main__':verify()
