"""Lossless sequence labels and compact FULL receipt references. Never rerun a fight."""
from rp_roots10 import *
from rp_native10 import grouped,phasefile,finalpath,paths,config8
from rp_query8 import request
from metrics7 import write_csv
import gzip,csv,io

PHASES={'pilot':('PN','HP'),'held':('A','B','HA','HB'),'five':('FA','FB')}
OWNER={v:name for name,lst in PHASES.items() for v in lst}
def frozen(name):return fast(R/name)
def setup(role):return frozen(role+'.json.gz')
def observe(g):return frozen('observations-'+g+'.json.gz')
def put(name,item):
    path=R/name
    raw=orjson.dumps(item,option=orjson.OPT_SORT_KEYS|orjson.OPT_SERIALIZE_NUMPY)
    if name.endswith('.gz'):raw=gzip.compress(raw,compresslevel=4,mtime=0)
    if path.exists():assert path.read_bytes()==raw
    else:
        t=path.with_suffix('.stage')
        with t.open('xb') as f:
            f.write(raw);f.flush();os.fsync(f.fileno())
        t.rename(path)
def publish(data):
    for k,v in data.items():
        if v:write_csv(R/(k+'.csv'),v)

def describe(content):
    sources=[];trees=[];selected=[];domains=[];runs=[];timings=[]
    for role in PHASES:
        obj=content[role];f=obj['lock'];panel=obj['roots'];p=f['prediction']
        assert f['inputs']==obj['source']
        timings.append(dict(role=role,**f['clocks']))
        for sub in panel['subjects']:
            sources.append(dict(role=role,seed=sub['seed'],status=sub['status'],act=sub.get('act'),region=sub.get('region'),
                preferred=sub.get('preferred'),windows=sub.get('root'),reason=sub.get('reason'),steps=sub.get('chosen'),
                horizon=sub.get('length'),ref=sub.get('ref'),terminal=sub.get('terminal'),wall=sub.get('wall')))
        for v in f['keys']:domains.append(dict(role=role,**v))
        for k,entries in p['trees'].items():
            for t in entries:
                trees.append(dict(role=role,id=k,**{a:t[a] for a in ('path','deck','state','N','H','added','proof')}))
        for v in p['results']:
            for h,choices in v['picks'].items():
                for d,c in choices.items():
                    selected.append(dict(role=role,id=v['id'],enemy=v['enemy'],run=v['run'],arm=v['arm'],
                        horizon=int(h),method=d,path=c['path'],trace=c['trace'],logical=sum(q['count'] for q in c['trace'])))
        if role=='held':
            for s,d in p['nets'].items():
                for a,hashcode in d.items():
                    runs.append(dict(run=s,arm=a,model=hashcode,file=f'outer-replay-9/results/weights-{s}.npz',
                        sha256=p['fingerprints'][s]))
    return dict(sources=sources,nodes=trees,selected=selected,keys=domains,weights=runs,inference=timings)

def scales():
    # Preserve the exact H scales estimated by RP9. Derive V7 jitter in N units.
    data=fast(EIGHT/'results/corpus.json.gz')['data']['train']
    terms=defaultdict(list)
    for b in data:
        e=b['t']['enemy']
        for h in ('N','H'):terms[e,h].extend(q['net'] for q in b[h])
    out={}
    for r in fast(PR/'groups.json.gz')['scales']:
        e=r['enemy']
        a={h:max(20.,fmean(x*x for x in terms[e,h])**.5) for h in ('N','H')}
        assert abs(a['H']-r['rms'])<1.e-7
        out[e]=dict(**a,n=len(terms[e,'N']))
    return out

def archive_setup():
    gate(200000000,False)
    R.mkdir(exist_ok=True)
    put('config.json',read(PLAN))
    put('scales.json',scales())
    for role in PHASES:
        f=fast(lockfile(role))
        put(role+'.json.gz',dict(role=role,lock=f,roots=fast(open_pin(f['inputs'])),
            source=pin(paper(role)),decision=pin(lockfile(role))))
    publish(describe({k:setup(k) for k in PHASES}))
    print('setup and frozen scores exported',flush=True)

def materialize(g):
    doc=setup(OWNER[g]);panel=doc['roots'];f=doc['lock']
    tasks=f['tasks'][g];closed=fast(phasefile(g))
    assert closed['complete'] and closed['plan']==sig(tasks) and closed['lock']==doc['decision']
    assert closed['at']>=datetime.fromisoformat(f['time']).timestamp()
    groups=grouped(tasks)
    out=[]
    for (q,ts),ref in zip(groups.items(),closed['refs'],strict=True):
        assert open_pin(ref)==finalpath(g,q)
        audit=fast(finalpath(g,q))
        assert audit['plan']==sig(ts) and audit['key']==list(q) and audit['lock']==doc['decision']
        chunks=[]
        for t,proof,receipt in zip(ts,audit['rows'],audit['refs'],strict=True):
            u=panel['db'][t['id']]
            raw,full,missing=paths(t)
            path=open_pin(receipt);d=fast(path)
            assert proof['task']==sig(t)
            if 'partial' in proof:
                assert not audit['ok'] and path==missing and d['cfg']==sig(config8(u,t))
                bad=fast(open_pin(d['partial']))
                assert len(bad['partial'])==proof['partial']==d['n']
                chunks.append(dict(task=t,partial=d,executed=d['n']+1,receipt=receipt))
                continue
            assert path==full and d['t']==t and d['config']==sig(config8(u,t))
            assert open_pin(d['payload'])==raw
            assert proof['digest']==sig([(r['key'],r['actor'],r['cache'],r['proof']) for r in d['rows']])
            assert proof['counts']['battles']==len(d['rows'])==t['n']*len(t['moves'])
            chunks.append(dict(task=t,receipt=receipt,payload=d['payload'],config=d['config'],executed=len(d['rows']),
                               rows=d['rows']))
        out.append(dict(key=list(q),reference=ref,audit=audit,shards=chunks))
    return dict(g=g,phase=closed,blocks=out,ref=pin(phasefile(g)),owner=OWNER[g])

def counters(panel,d):
    g=d['g'];phase=d['phase'];blocks=d['blocks']
    lock=panel['lock']
    tasks=lock['tasks'][g];all_tasks=[]
    match={(v['id'],v['enemy'],v['k']):(v['key'],v['actor']) for v in lock['keys'] if v['g']==g}
    seen=set();aka=set()
    totals=Counter()
    audit_rows=[];exclusions=[]
    for b in blocks:
        a=b['audit'];tally=Counter();z=Counter()
        assert b['key']==a['key']
        ok=all('partial' not in c for c in b['shards'])
        assert ok==a['ok']
        items=[]
        for c,proof,ref in zip(b['shards'],a['rows'],a['refs'],strict=True):
            task=c['task'];all_tasks.append(task);items.append(task)
            assert c['receipt']==ref and sig(task)==proof['task']
            u=panel['roots']['db'][task['id']]
            assert task['depth']==len(u['menus']) and task['g']==g
            z['attempted']+=c['executed']
            z['intended']+=task['n']*len(task['moves'])
            if 'partial' in c:
                bad=c['partial']
                assert not ok and bad['n']==proof['partial']
                index,offset=divmod(bad['n'],task['n'])
                exclusions.append(dict(g=g,id=task['root'],enemy=task['enemy'],horizon=b['key'][2],
                    path=task['moves'][index],k=offset,reason=bad['reason'],n=bad['n'],payload=bad['partial']))
                continue
            rows=c['rows']
            assert proof['digest']==sig([(r['key'],r['actor'],r['cache'],r['proof']) for r in rows])
            tally.update(proof['counts'])
            for i,r in enumerate(rows):
                j,k=divmod(i,task['n'])
                assert (j,k,task['arms'])==(r['a'],r['k'],r['h'])
                assert (r['key'],r['actor'])==match[task['root'],task['enemy'],k]
                p=tuple(task['moves'][j])
                assert (task['root'],task['enemy'],p,k) not in seen
                seen.add((task['root'],task['enemy'],p,k))
                assert r['cache'] not in aka and r['proof']
                aka.add(r['cache'])
                assert r['start']==(999 if task['arms']=='H' else u['start']['max'])
                assert r['start']-r['end']==r['net'] and int(r['end']>0)==r['won']
                z.update(full=1,deaths=1-r['won'],cpu_play=r['play'],cpu_proof=r['verify'],
                    actions=r['n'],B=r['counts'].get('b_verified',0),C=r['counts'].get('c_verified',0))
        assert sig(items)==a['plan'] and dict(tally)==a['total']
        for k,l in [('full','battles'),('actions','actions'),('B','B'),('C','C')]:assert z[k]==tally[l]
        z['accepted']=z['full'] if ok else 0
        totals.update(z)
        audit_rows.append(dict(g=g,root=b['key'][0],enemy=b['key'][1],horizon=b['key'][2],ok=int(ok),
            **{k:z[k] for k in ('intended','attempted','full','accepted','cpu_play','cpu_proof','actions','B','C','deaths')},
            sha256=b['reference']['sha256']))
    assert len(tasks)==len(all_tasks) and set(map(sig,tasks))==set(map(sig,all_tasks))
    assert totals['intended']==phase['scheduled'] and phase['plan']==sig(tasks)
    sec=phase['finished']-phase['at']
    total=dict(g=g,questions=len(blocks),quarantined=sum(1-r['ok'] for r in audit_rows),seconds=sec,
        per_s=totals['accepted']/sec,**{k:totals[k] for k in ('intended','attempted','full','accepted','cpu_play','cpu_proof','actions','B','C','deaths')})
    return total,audit_rows,exclusions
def audits(groups):
    summary=[];blocks=[];errors=[]
    for g in groups:
        t,b,e=counters(setup(OWNER[g]),observe(g))
        summary.append(t);blocks+=b;errors+=e
    return dict(costs=summary,blocks=blocks,unresolved=errors)
def publish_phase(g):
    gate(600000000,False)
    d=materialize(g)
    put('observations-'+g+'.json.gz',d)
    print(counters(setup(OWNER[g]),observe(g))[0],flush=True)

if __name__=='__main__':
    gc.disable()
    for cmd in sys.argv[1:]:
        if cmd=='setup':archive_setup()
        else:publish_phase(cmd)
