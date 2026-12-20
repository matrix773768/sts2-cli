"""Operational accounting from raw timers. World CPU includes independent native reads; active CPU excludes second tape readers."""
from bv import *
from collections import Counter,defaultdict
from evidence8 import native
from statistics import median
def telemetry():
    samples=[];logs=[]
    for p in sorted((U/'telemetry').glob('*.jsonl')):
        d=[orjson.loads(line) for line in p.read_bytes().splitlines()]
        if not d:continue
        samples+=d
        logs.append([d[0][0],d[-1][0],len(d),d[0][-1],p.name])
    return dict(min_free=min(x[1] for x in samples),ram_low=min(x[3] for x in samples),
        ac=Counter(str(x[2]) for x in samples),polls=len(samples),supervisors=sorted(logs))
def tally():
    ops=telemetry()
    sessions={};faults=[];stats={}
    for p in (U/'incidents').glob('*.json'):
        r=load(p)
        msg=r['trace'].strip().splitlines()
        kind='pipe' if 'proc.stdin.' in r['trace'] else 'native panic' if 'RUST_BACKTRACE' in r['trace'] else msg[-1][:80]
        faults.append([r['args'],p.name,kind])
    retry=[]
    for p in sorted((U/'recovery/single-blocks').glob('*/*.gz')):
        x=load(p);i=x['indices']
        retry.append(dict(phase=p.parent.name,block=p.name,count=len(i),passed=sum(x['receipts'][k]['passed'] for k in i),
            wall=x['retry_wall'],cpu=sum(r['cpu'] for r in x['failed'])/1e9,original=x['original'],current=digest(p)))
    for folder in sorted((U/'blocks').iterdir()):
        if not folder.is_dir():continue
        phase=folder.name
        paths=sorted(folder.glob('*.gz'))
        if not paths:continue
        counters=Counter();proof=Counter();wall=[];interval=[];caps=[]
        for p in paths:
            v=load(p);rows=v['receipts']
            assert len(rows)==v['count']
            wall.append(v['wall']);interval.extend([v['start'],v['finish']])
            counters.update(dict(jobs=len(rows),cpu=v['cpu'],raw_bytes=v['size'],gen=v['gen_s']))
            for r in rows:
                assert r['verification'] in ('FULL','FULL-prefix')
                counters[r['verification']]+=1;counters['fights']+=r['battles'];proof.update(r['counts'])
                if r['status']=='ActionLimit':
                    a=load(U/r['path']);f=a['world']['ov_fights'][-1]
                    caps.append([r['path'],f['entry']['act'],f['floor'],f['room'],f['enc'],r['metrics']])
        assert all(proof[g+'_submitted']==proof[g+'_passed'] for g in 'bc')
        sessions[phase]=dict(counters,proof=proof,limits=caps,wall=sum(wall),first=wall[0],blocks=len(wall),median=median(wall),
            begin=min(interval)-T0,finish=max(interval)-T0)
    for phase in ['training','dev','panel','probe']:
        paths=sorted((U/'single-blocks'/phase).glob('*.gz'))
        d=[load(f) for f in paths]
        walls=[v['wall'] for v in d]
        stats[phase]=dict(blocks=len(d),wall=sum(walls),median=median(walls),first=walls[0],gen=sum(x['gen'] for x in d),
            start=min(x['start'] for x in d)-T0,end=max(x['start']+x['wall'] for x in d)-T0)
    q=[load(f) for f in (U/'complete/training').glob('*.json')]
    costs={k:{a:sum(z['costs'][k][a] for z in q) for a in ['cpu','wall','jobs']} for k in q[0]['costs']}
    book=dict(telemetry=ops,natural=sessions,active=stats,train_schedule=costs,
        incidents=sorted(faults),retry=retry,start_free=load(U/'start.json')['free'],current=shutil.disk_usage(U).free,
        t=stamp(),elapsed=elapsed(),free_floor=100000000000)
    return native(book)
if __name__=='__main__':
    z=tally()
    print(z['telemetry']['min_free'],z['train_schedule'],flush=True)
    if sys.argv[1:] == ['final']:
        put(OUT/'resources.json',z)
