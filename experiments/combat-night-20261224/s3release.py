"""Seal STORAGE-3 or verify sealed receipt. No game calls, model updates or disposal operations."""
from s3check import *
import nbase,csv,io
ST=D/'storage'
RESULT=REPO/'docs/storage-3-results.md'
def table(name,header,rows):
    q=io.StringIO();x=csv.writer(q,lineterminator='\n');x.writerow(header);x.writerows(rows)
    nbase.put(ST/name,q.getvalue())
def measure():
    return count([S,H/'s3release.py',*[x for x in H.glob('s3*.py')if x.name!='s3release.py'],ST,RESULT])
def totals():
    z=get(S/'delta.gz')
    paid=get(S/'paid.gz')
    a=get(S/'classification.json')
    by=Counter();nums=Counter()
    for name,(row,digest,stage,num) in paid.items():
        k='/'.join(name.split('/')[:3]);by[k]+=row[5];nums[k]+=1
    before=get(S/'begin.json');after=get(S/'end.json')
    info={}
    for case in ('pre','post'):
        archive=get(S/f'proof-{case}.gz');rec={}
        assert len(archive['pins'])==9
        for name,h in archive['pins'].items():
            f=S/('proof-'+case)/name;v=get(f)
            assert sha(f)==h and not v['errors']
            rec[f.stem]=[v['n'],v['size'],v['skipped'],v['inventory']]
        info[case]=rec
    for k,(n,b,s,h) in info['post'].items():
        assert info['pre'][k][3]==h and info['pre'][k][0]==n+s
    assert sum(v[2]for v in info['post'].values())==z['files']
    assert z['files']==len(paid)==sum(nums.values())
    assert a['physical']==z['before']==z['gross']+z['after'] and z['gross']==sum(by.values())
    assert len(orjson.loads(get(S/'cold.json')['models']['output']))==21
    assert not get(S/'lookup.gz')['exceptions']
    tasks=[(k,r[0],r[1],r[2],r[3],nums[k],by[k],r[1]-by[k],r[4])for k,r in a['rows'].items()]
    tasks.sort(key=lambda r:-r[7])
    assert sum(x[7]for x in tasks)==z['after']
    stages=['pilot','grm','por'];fe=[]
    for stage in stages:
        v=get(S/stage/'finished.json');assert not v['skips']
        fe.append([stage,v['n'],v['allocated'],v['after'],v['plan'],sha(S/stage/'finished.json')])
    observations=[before['free'],before['after'],after['free'],after['after'],nbase.BEGIN['health']['free']]
    observations.extend(x[-1] for d in (before,after) for x in d['samples'])
    observations.extend(x['free']for f in ['proof-pre.gz','proof-post.gz','reduce/done.json'] for x in get(S/f)['samples'])
    observations.extend(q[-1]for q in z['batches'])
    for p in (nbase.HOME/'meter').glob('*.jsonl'):
        observations.extend(v['free']for v in map(orjson.loads,p.read_bytes().splitlines()) if v['at']<=after['stop'])
    assert min(observations)>70*10**9
    return z,tasks,info,fe,dict(before=before['free'],after=after['after'],delta=after['after']-before['free'],low=min(observations),
        start=before['start'],stop=after['stop'])
def inventory():
    refs={}
    # Two fixture hardlinks are included as two names. Only one allocation is charged.
    errors=[]
    for p in walk(long(S),errors):
        p=Path(p);k=p.relative_to(long(S)).as_posix()
        if k=='closed.json':continue
        refs[k]=sha(p)
    assert not errors
    return refs
def close():
    assert not (S/'closed.json').exists()
    z,tasks,info,fe,vol=totals()
    table('stages.csv',['stage','files','allocated','free','plan','receipt'],fe)
    table('batches.csv',['stage','id','done','skip','allocated','intent','receipt','free'],z['batches'])
    header=['unit','names','start','candidate_names','upper','removed','charged','end','storage2_retained']
    table('units.csv',header,tasks);table('top20.csv',header,tasks[:20])
    table('witness.csv',['project','n_pre','bytes_pre','n_post','bytes_post','removed','inventory'],
        [[k,*info['pre'][k][:2],*v]for k,v in sorted(info['post'].items())])
    files=inventory()
    closemsg=dict(when=now(),policy='only this 20261224 v2.0 transaction; expired',delta=sha(S/'delta.gz'),pins=files,
        verify={p.name:sha(p)for p in H.glob('s3*.py')},volume=vol)
    seal(S/'closed.json',closemsg)
    q=dict(external=sha(S/'closed.json'),files=len(files),gross=z['gross'],volume=vol,delta=closemsg['delta'],
        names=z['files'],baseline=z['before'],ending=z['after'],s_dir=count([S]))
    nbase.put(ST/'receipt.json',q)
    print('SEALED',q)
def verify(full=False):
    sealmeta=get(S/'closed.json');stub=get(ST/'receipt.json')
    assert stub['external']==sha(S/'closed.json')
    assert sealmeta['pins']==inventory()
    assert all(sha(H/k)==h for k,h in sealmeta['verify'].items())
    z=get(S/'delta.gz')
    assert stub['delta']==sha(S/'delta.gz') and stub['gross']==z['gross']==z['before']-z['after']
    assert stub['s_dir']==count([S])
    assert all(get(S/r/'finished.json')['skips']==0 for r in ('pilot','grm','por'))
    if full:
        paid,table=receipts(['pilot','grm','por'])
        assert table==z['batches'] and get(S/'paid.gz')==paid
        observed.clear();assert list(compare('end',paid))==[z['n'],z['after']]
    print('VERIFIED',stub['external'],stub['gross'],'full' if full else 'sealed')
if __name__=='__main__':
    if sys.argv[1:]==['close']:close()
    elif sys.argv[1:]==['measure']:print(measure())
    else:verify('--deep'in sys.argv)
