"""Final integrity receipt, including the activated configuration and native proof chain."""
from common_p2 import *
from datetime import datetime,timezone,timedelta
import subprocess,ast,hashlib
from release_p2 import specification,CONFIG,validate
T0=datetime.fromisoformat("2026-12-19T22:54:00+08:00").timestamp()
def cli():
    cfg=verify_lock()
    s=cfg['seeds'][0]
    raw=subprocess.check_output([sys.executable,'-B','-X','utf8','engine/OuterBuild/official20.py',str(s)],cwd=R,timeout=240)
    result=ast.literal_eval(raw.decode('utf-8').splitlines()[-1])
    old=load(O/'confirm'/f'{s}-P2.gz')
    assert result['verified'] and result['verification']=='FULL' and result['outer']=='P2'
    assert result['combat']==cfg['combat'] and result['signature']==old['signature'] and result['seed']==s
    assert result['status']==old['status'] and result['clear2']==(old['status']=='Boss2Clear')
    put(OUT/'cli.json',result)
    print('verified default CLI',s,result['signature'])
def active():
    cfg=verify_lock()
    spec=validate(load(CONFIG))
    assert spec==specification()==load(O/'candidate.json')
    for k in ['collector','value','actor']:assert digest(A/spec[k]['path'])==spec[k]['sha256']
    for role in ('accept','probe'):
        run=load(OUT/(role+'.json'))
        assert run['spec']==sig(spec)
        ids=cfg['replay'][::-1] if role=='accept' else cfg['replay'][:2]
        assert [r['index'] for r in run['rows']]==ids
        for row in run['rows']:
            assert row['seed']==cfg['seeds'][row['index']]
            assert row['signature']==load(O/'confirm'/f"{row['seed']}-P2.gz")['signature']
    assert digest(Y/'stop-after-deploy.json')==load(U/'identity.json')['stop']
    assert not (O.parents[1]/'outer-learn-1').exists()
    assert not (O/'stop').exists()
    assert load(OUT/'cli.json')['signature']==load(OUT/'probe.json')['rows'][0]['signature']
    assert digest(U/'closed.json')==cfg['parent']
    limit=load(OUT/'limit-replay.json')
    diag=load(OUT/'limit.json')
    assert limit['source']==diag['original']==digest(O/'prefix.gz')
    assert diag['extended']==digest(O/'extended/result.gz')
    assert limit['seed']==cfg['seeds'][diag['position']]==diag['seed']
    assert limit['outer']=='P2' and limit['steps']==diag['same_prefix']==2500
    assert limit['clear1'] and limit['clear2'] is None and limit['status']=='ActionLimit'
    assert limit['prefix_verified'] and not limit['verified'] and limit['verification']=='FULL-prefix'
    assert limit['signature']==load(O/'prefix.gz')['signature']
    verify_tables(cfg,limit)

def verify_tables(cfg,limit):
    from collections import Counter
    info=load(OUT/'confirmation.json')
    runs=readcsv(OUT/'settled.csv')
    entries=readcsv(OUT/'entries.csv')
    assert [int(r['seed']) for r in runs]==cfg['seeds']
    assert Counter(r['status'] for r in runs)==dict(Death=742,Boss2Clear=281,ActionLimit=1)
    win=next(r for r in runs if r['status']=='Boss2Clear')
    smoke=load(OUT/'clear-replay.json')
    assert smoke['seed']==int(win['seed'])==cfg['seeds'][smoke['index']]
    assert smoke['signature']==win['signature'] and smoke['status']=='Boss2Clear'
    assert smoke['clear1'] and smoke['clear2'] and smoke['verified'] and smoke['verification']=='FULL'
    assert readcsv(OUT/'exclude.csv')==[{k:str(v) for k,v in x.items()} for x in load(O/'reservation.json')['reserved']]
    assert [int(r['seed']) for r in runs if r['clear2']=='?']==[limit['seed']]
    assert len(entries)==info['entries']==1683
    by_key={(int(r['seed']),int(r['act'])):r for r in entries}
    assert len(by_key)==len(entries)
    for r in runs:
        seed=int(r['seed'])
        raw=O/'prefix.gz' if seed==limit['seed'] else O/'confirm'/f'{seed}-P2.gz'
        assert r['sha256']==digest(raw)
        for act in (1,2):
            b=by_key.get((seed,act))
            assert bool(b)==bool(int(r[f'reach{act}']))
            if b:
                assert b['receipt']==r['sha256'] and b['win']==r[f'clear{act}']
            else:
                assert r[f'clear{act}']!='1'
    for act,values in info['acts'].items():
        for field in ('reach','clear','elite','won_elite','camp','rest','smith','route_switch','rest_switch'):
            assert sum(int(r[field+act]) for r in runs if r[field+act]!='?')==values[field]
    bosses=Counter(r['enemy'] for r in entries if r['act']=='2')
    wins=Counter(r['enemy'] for r in entries if r['act']=='2' and r['win']=='1')
    assert bosses==dict(KAISER_CRAB_BOSS=239,KNOWLEDGE_DEMON_BOSS=229,THE_INSATIABLE_BOSS=244)
    assert wins==dict(KAISER_CRAB_BOSS=56,KNOWLEDGE_DEMON_BOSS=90,THE_INSATIABLE_BOSS=135)
def inventory():
    files={}
    for p in sorted(O.rglob('*')):
        if not p.is_file() or p.name in ['closed.json','inventory.json.gz']:continue
        assert not p.is_symlink() and p.resolve().is_relative_to(O.resolve())
        assert p.suffix not in ('.tmp','.part','.partial')
        files[p.relative_to(O).as_posix()]=[p.stat().st_size,digest(p)]
    return files
def request_paths():
    files=[CONFIG,R/'docs/outer-route-p2-results.md']
    files.extend(p for p in HERE.rglob('*') if p.is_file() and p!=OUT/'closed.json' and '__pycache__' not in p.parts)
    files.extend((R/'engine/OuterRoute').glob('*.py'))
    files.append(R/'engine/OuterRoute/.gitattributes')
    files.extend(R/'engine'/k for k in ('OuterBuild/official20.py','OuterBuild/study20.py','OuterBuild/safety20.py',
                 'OuterBuild/runtime20.py','OuterValue/ov_collect.py','OuterPolicy/op_play.py','OuterPolicy/op_accept.py'))
    return {p.relative_to(R).as_posix():hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest() for p in sorted(files)}
def costs():
    logs=[orjson.loads(z) for p in (O/'telemetry').glob('*.jsonl') for z in p.read_bytes().splitlines()]
    assert min(z[1] for z in logs)>100e9 and all(z[2]==1 for z in logs)
    return dict(samples=len(logs),min_free=min(z[1] for z in logs),min_ram_available=min(z[3] for z in logs),
                ac=True,raw_bytes=sum(p.stat().st_size for p in O.rglob('*') if p.is_file()),
                incident_attempts=len(list((O/'incidents').glob('*.json'))),elapsed=time.time()-T0)
def close():
    safe()
    active()
    refs=inventory()
    if (O/'inventory.json.gz').exists():
        assert load(O/'inventory.json.gz')==refs
    else:
        save(O/'inventory.json.gz',refs)
    t=time.time()
    seal=dict(status='complete',base=HEAD,t=t,elapsed=t-T0,local=datetime.fromtimestamp(t,timezone(timedelta(hours=8))).isoformat(),
              inputs=digest(O/'lock.json'),config=digest(CONFIG),manifest=digest(O/'inventory.json.gz'),files=len(refs),
              repo=request_paths(),resources=costs(),promotion='P2',push=False,next=None)
    put(OUT/'closed.json',seal)
    put(O/'closed.json',seal)
    print(seal['local'],seal['resources'])
def check_archive():
    active()
    z=load(O/'closed.json')
    assert z==load(OUT/'closed.json')
    assert digest(O/'inventory.json.gz')==z['manifest'] and digest(CONFIG)==z['config']
    assert request_paths()==z['repo']
    assert inventory()==load(O/'inventory.json.gz')
    print('archive verified',z['files'],len(z['repo']))
if __name__=='__main__':
    {'cli':cli,'check':check_archive,'publish':close,'costs':lambda:print(costs())}[sys.argv[1]]()
