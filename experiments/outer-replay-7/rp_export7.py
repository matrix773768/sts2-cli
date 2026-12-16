"""Compact, self-contained corpus and readout. Heavy FULL tapes stay in the local asset directory."""
from rp_train7 import *
from metrics7 import tabs,write_csv
import zlib
from collections import defaultdict

def put(path,obj):
    val=orjson.dumps(obj,option=orjson.OPT_SORT_KEYS|orjson.OPT_SERIALIZE_NUMPY)
    if path.suffix=='.gz':
        import gzip
        val=gzip.compress(val,compresslevel=5,mtime=0)
    if path.exists():
        assert path.read_bytes()==val,path
    else:
        parent=path.parent
        parent.mkdir(parents=True,exist_ok=True)
        temp=path.with_suffix('.stage')
        temp.write_bytes(val)
        temp.rename(path)

def compact(u):
    return {k:u[k] for k in ('id','seed','origin','lineage','act','role','step','start','menus','region',
                               'kind','ref','preflight','eligible_count')}|dict(tape=u['tape'])

def export_setup():
    cfg=fast(FROZEN)
    fit=fast(WEIGHTS)
    locks=fast(CHOICES)
    assert locks['weights']==pin(WEIGHTS) and locks['registry']==sig(fit['meta']['atlas'])
    assert locks['frozen']==pin(FROZEN) and fit['frozen']<locks['at']
    OUT.mkdir(parents=True,exist_ok=True)
    check=open_pin(locks['arrays'])
    to=OUT/'models.npz'
    if not to.exists():
        tmp=to.with_suffix('.stage')
        shutil.copyfile(check,tmp)
        tmp.rename(to)
    assert sha(to)==locks['arrays']['sha256']
    put(OUT/'training.json.gz',fit)
    put(OUT/'lock.json.gz',locks)
    put(OUT/'frozen.json.gz',cfg)
    put(OUT/'partition.json.gz',dict(partition=fast(PLAN),extra=fast(EXTRA),more=fast(MORE),design=fast(DESIGN)))
    put(OUT/'tests.json.gz',dict(tests=fast(DES/'smoke.json'),speed=fast(DES/'speed-cuda.json')))
    prior=read(PLAN)
    roster=assignments()+[('train',v['seed'],False) for v in read(MORE)['order']]
    assert len(roster)==len(set(s for r,s,h in roster))
    rows=[]
    for r,s,h in roster:
        d=fast(LIB/f'{s}.json.gz')
        v=d['summary']
        assert v['role']==r
        z=v.get('lineage') or {}
        rows.append(dict(seed=s,role=r,origin=v['origin'],status=v.get('status','technical'),
            regression=z.get('regression'),attempt=z.get('attempt'),rp6=z.get('rp6'),root=v['root'],eligible=v['eligible'],
            rejected=v['rejected'],source=v.get('ref'),registered=sig(v)))
    write_csv(OUT/'sources.csv',rows)
    write_csv(OUT/'curve.csv',[dict(step=m['step'],arm=a,seconds=m['train_s'],norm=m['grad'][a],**d)
              for m in fit['curve'] for a,d in m['dev'].items()])
    pilot=[]
    for summary in read(DESIGN)['pilots']:
        d=fast(open_pin(summary['ref']))
        pilot.append(dict(region=summary['reg'],enemy=summary['e'],n=summary['n'],cpu=summary['cpu'],verify=summary['verify'],
            wall=summary['seconds'],total_bytes=summary['bytes'],wins=summary['wins'],native_pick=True,
            legacy=summary['legacy'],aba=len(d['aba']),progress=fit['meta']['atlas'][summary['e']]['known'],
            rosters=[v['proof']['entry']['rp7']['roster'] for v in d['data']],ref=summary['ref']))
    write_csv(OUT/'registry.csv',pilot)
    keep=fit['meta']['names']+['dev','probe']+TEST
    ids={t['id'] for name in keep for t in items(name)}
    catalog={k:compact(problem(k)) for k in sorted(ids)}
    put(OUT/'problems.json.gz',catalog)
    print('registered',len(rows),'problems',len(catalog),flush=True)

def data_for(name):
    plan=fast(PH/name/'closed.json.gz')
    assert plan['complete']
    tasks=items(name)
    times=Counter()
    rows=[]
    refs=[]
    for t in tasks:
        key=sig(t)
        if key in plan.get('missing',{}):
            assert not has(t)
            continue
        d=receipt(t)
        assert plan['refs'][key]==pin(locations(t)[1])
        refs.append([plan['refs'][key],d['payload']])
        times.update(blocks=1,fights=len(d['rows']),bytes=d['payload']['bytes']+refs[-1][0]['bytes'])
        for r in d['rows']:
            times.update(wins=r['won'],play=r['play'],verify=r['verify'])
        keep=[{k:v[k] for k in ('a','k','key','actor','start','opened','end','net','won','stage','z','pots','tail','n','play','verify')}
              |dict(cpu=v['play']+v['verify']) for v in d['rows']]
        rows.append(dict(t=t,config=d['config'],rows=keep,receipt=refs[-1][0]['sha256'],payload=refs[-1][1]['sha256']))
    sec=plan['end']-plan['start']
    print(name,len(tasks),times['fights'],flush=True)
    return rows,dict(group=name,**dict(times),wall=sec,throughput=plan['new']/sec,scheduled=plan['new'],
                     lock=pin(PH/name/'closed.json.gz'))

def duplicates(catalog,phases,strict=False):
    identities=defaultdict(set)
    seen=defaultdict(set)
    def key(u,seq):
        s=inputs(assemble(u,seq),'full')
        if strict:
            return sig([s['deck'],s['relics'],s['fairy']])
        return sig([s['deck'],s['relics'],s['fairy'],s['cap'],s['belt'],s['gold'],s['act']])
    for rows in phases:
        for v in rows:
            t=v['t']
            u=catalog[t['id']]
            role=t['role']
            for x in t['moves']:
                k=key(u,x)
                seen[role].add(k)
                identities[k].add(role)
    crossing={k:v for k,v in identities.items() if len(v)>1}
    bad={k for k,u in catalog.items() if u['role'] in ('held','late') and
         any(key(u,x) in crossing for x in actions(u))}
    return dict(bad=sorted(bad),unique=len(identities),by_role={k:len(v) for k,v in seen.items()},
        cross={k:sorted(v) for k,v in crossing.items()})

def export_results():
    lock=fast(OUT/'lock.json.gz')
    catalog=fast(OUT/'problems.json.gz')
    selections={sig(x['t']):x for x in lock['rows']}
    train=fast(WEIGHTS)['meta']['names']
    phases={}
    bills=[]
    held=[]
    for name in train+['dev','probe']+TEST:
        path=PH/name/'closed.json.gz'
        if not path.exists():
            assert name=='confirm2'
            continue
        if name in TEST:
            assert datetime.fromisoformat(lock['at']).timestamp()<fast(path)['start']
        units,b=data_for(name)
        bills.append(b)
        if name in TEST:
            for v in units:
                x=selections[sig(v['t'])]
                assert x['t']==v['t']
                held.append(dict(**v,choice=x['choice'],p=x['p']))
        phases[name]=units
    print('label totals',sum(t['fights'] for t in bills),flush=True)
    missing={}
    for name in phases:
        lock=fast(PH/name/'closed.json.gz')
        for t in items(name):
            r=lock.get('missing',{}).get(sig(t))
            if r:
                err=fast(open_pin(r))
                missing[sig(t)]=dict(t=t,reason=err['error'],partial=len(err['partial']),ref=r)
    put(OUT/'incomplete.json.gz',missing)
    write_csv(OUT/'cost_by_group.csv',bills)
    by=duplicates(catalog,[v for k,v in phases.items() if k!='probe'])
    by['strict']=duplicates(catalog,[v for k,v in phases.items() if k!='probe'],True)
    by['incomplete']=sorted({v['t']['id'] for v in missing.values()})
    put(OUT/'duplicates.json.gz',by)
    put(OUT/'observations.json.gz',phases)
    print('distinct',by['unique'],by['by_role'],'duplicates',len(by['cross']),'rejected in sensitivity',len(by['bad']),flush=True)
    tables=tabs(held,set(catalog)-set(by['strict']['bad']))
    from metrics7 import summarize
    for key,exclude in [('resource_overlap',by['bad']),('intact_root',by['incomplete'])]:
        rows=[dict(x,scope=key) for x in summarize(tables['paired'],set(catalog)-set(exclude)) if x['scope']=='unique']
        tables['stats'].extend(rows)
    for k,rows in tables.items():
        write_csv(OUT/(k+'.csv'),rows)
    for t in tables['stats']:
        if t['group']=='confirm' and t['scope']=='all':
            print(t['a'],t['b'],t['worlds'],t['delta'],t['lo'],t['hi'],t['death_delta'],flush=True)
if __name__=='__main__':
    gate(600000000)
    if 'setup' in sys.argv: export_setup()
    if 'results' in sys.argv: export_results()
