"""Small read-only source plus mock thresholds. Only the scratch directory is written."""
import sys,gzip,io,json,hashlib,uuid
from pathlib import Path
from guard5 import G,plan,decide,sample,supervise
from reader5 import records,checked
def simulated():
    v=dict(ram=10*G,commit=20*G,limit=40*G,pages=[dict(drive='C:',allocated=10*G,used=G,peak=G)],volumes={'C:':81*G})
    p=plan({'C:':[G]*5},G,G)
    cases=[
        ({},'GO'),(dict(ram=7*G),'GO'),(dict(ram=7*G-1),'HOLD'),(dict(ram=4*G),'STOP'),
        (dict(commit=31*G),'HOLD'),(dict(commit=34*G),'STOP'),(dict(limit=0),'UNKNOWN_HOLD'),
        (dict(pages=[]),'UNKNOWN_HOLD'),(dict(volumes={}), 'UNKNOWN_HOLD'),
        (dict(volumes={'C:':80*G}),'GO'),(dict(volumes={'C:':80*G-1}),'HOLD'),
        (dict(volumes={'C:':72*G}),'STOP'),(dict(volumes={'C:':70*G-1}),'STOP'),
        (dict(volumes={'C:':81*G,'D:':90*G}),'UNKNOWN_HOLD'),
        (dict(volumes={'C:':81*G,'D:':71*G}),'STOP')]
    for change,expected in cases:assert decide(dict(v,**change),p)==expected
    assert decide(v,None)=='UNKNOWN_HOLD'
    assert decide(v,plan({'C:':[0,0,0,0,-1]},G,G))=='UNKNOWN_HOLD'
    good=gzip.compress(b'{"x":"[]"}\n{"x":"2"}\n')
    assert len(list(records(io.BytesIO(good),len(good),'jsonl')))==2
    bad=[(good,dict(unit=3)),(good,dict(total=3)),(good,dict(count=1)),(good[:-3],{}),
         (gzip.compress(b'['*65+b'0'+b']'*65),{}),(gzip.compress(b'0 '*6000),dict(ratio=2))]
    for data,args in bad:
        try:list(records(io.BytesIO(data),len(data),'jsonl',**args))
        except (ValueError,EOFError,OSError):continue
        raise AssertionError(args)
    return dict(gate=len(cases)+2,invalid_logs=len(bad))
def run(out):
    assert __debug__
    root=Path(__file__).resolve().parents[3]
    src=root/'sts2-assets/experiment-logs/combat-math-2/run01/phys/pace/0-3.gz'
    expected='b9fb8f695cb8bf17fd5c5e9b83e4cf7afb3a9a418be911b944cc7c48337352a1'
    assert src.stat().st_size==150479 and hashlib.sha256(src.read_bytes()).hexdigest()==expected
    out=Path(out).resolve()/('test-'+uuid.uuid4().hex);out.mkdir()
    x=simulated();live=sample([src,out])
    budget=plan({k:[2*10**6,4*10**6,2*10**6,16*10**6,4*10**6]for k in live['volumes']},400*10**6,400*10**6)
    assert decide(live,budget)=='GO'
    final=out/'checkpoint.json'
    data=supervise(src,expected,final,budget)
    old=final.read_bytes()
    # Known bounded pilot only. Compute independent reference with the original row order.
    with gzip.open(src)as f:raw=f.read(4802216)
    assert len(raw)==4802215
    rows=json.loads(raw)['logs']
    assert data['count']==len(rows)==4
    for k in ('loss','cpu','steps'):assert data[k]==sum(row[k]for row in rows)
    assert data['trace']==hashlib.sha256(b''.join(bytes.fromhex(row['fingerprint'])for row in rows)).hexdigest()
    del rows,raw
    for mode in ('offline','stop','active','on_publish'):
        calls=0
        def probe(roots):
            nonlocal calls
            calls+=1
            v=sample(roots)
            if mode=='offline'and calls==1:raise OSError('mock outage')
            if mode=='stop'and calls==2:v['ram']=4*G
            if mode=='active'and calls==3:v['commit']=v['limit']
            if mode=='on_publish'and calls>2 and list(out.glob('*.part')):v['volumes']['C:']=69*G
            return v
        target=out/(mode+'.json')
        try:supervise(src,expected,target,budget,probe=probe,interval=0.05)
        except RuntimeError as exc:assert 'no dispatch or publication'in str(exc)
        else:raise AssertionError(mode)
        assert not target.exists() and final.read_bytes()==old
    assert any(r['phase']=='tick'and r['decision']=='STOP'and r['snapshot']['job']['active']==1
               for path in out.glob('*.monitor.jsonl')for r in map(json.loads,path.read_text().splitlines()))
    assert any(json.loads(line)['breach']for path in out.glob('*.monitor.jsonl')for line in path.read_text().splitlines())
    result=dict(x,reader=data,simulated_aborts=4,checkpoint_intact=True,phase='pilot-only',budget=budget,
        note='All stop and breach records outside the reader.monitor file are simulated. Failed publication scratch retained.')
    with (out/'tests.json').open('x')as f:json.dump(result,f)
    print(out,result)
if __name__=='__main__':run(sys.argv[1])
