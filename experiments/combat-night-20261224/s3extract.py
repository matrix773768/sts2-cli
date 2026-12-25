"""Retired POR-1 development runs only. Preserve decisions, true resources, provenance and outer examples."""
from s3book import *
from win import locked,metadata,readh
from concurrent.futures import as_completed,ProcessPoolExecutor
import time
def keep(x,fields):return {k:x[k]for k in fields.split()if k in x}
def slim(v,seed,target):
    w=v['world']
    assert v['seed']==seed==w['world'] and v['verified'] and v['verification']=='FULL'
    assert w['steps']==len(w['tape']) and v['result']['tape']==w['tape'] and v['proof']['actual']
    assert v['proof']['outside'] and not v['result']['invalid']
    assert [v['status'],w['end']['hp'],int(v['status'] in ('Boss2Clear','BattleVictory')),sum(f['potions']for f in w['settled']),w['steps'],hjson(w['tape']),len(w['settled'])]==target
    assert all(w['tape'][j]==a for f in w['settled'] for j,a,_ in f['actions'])
    assert all(w['tape'][r['step']]==r['action'] and r['action']!=r['mask'] and 0<=r['action']<len(r['menu']) for r in w['rows'] if 'ov' in r)
    # Includes all menu, action, state, settlement and learning content; not the solver search/conditional trees.
    m={k:t for k,t in w.items() if k not in ('por','search_log')}
    m['real']=[keep(t,'step actor chosen count legal turn pending_root baseline_binding') for t in w['search_log']]
    m['root']=keep(w['por'],'public roots cap mode counts variant paid')
    a=keep(v,'seed variant status verified verification network policy_ns od_ns cpu research_policy offset inputs')
    a['world']=m
    return a
def one(entry):
    r,h,category,m=entry
    assert category=='por'
    tag,arm,seed,i,expect=m
    assert r[0]==relative(PP/f'runs/{tag}/raw/{arm}/{seed}.gz') and arm!='L'and tag in TAGS
    with locked(r[0]) as f:
        assert metadata(f)['v']==r[1:]
        body=readh(f)
        assert hashlib.sha256(body).hexdigest()==h and metadata(f)['v']==r[1:]
    v=orjson.loads(gzip.decompress(body))
    assert arm==v['arm'] and ('payload'in v)!=('duels'in v)
    arr=[v['payload']] if 'payload'in v else v['duels']
    assert len(expect)==len(arr)
    return [r[0],h,m,keep(v,'research arm code config'),[slim(a,seed,t) for a,t in zip(arr,expect)]]
def group(args):
    lab,i,rr=args
    file=S/lab/f'{i:05d}.gz'; index=file.with_suffix('.json')
    if index.exists():
        t=get(index);assert sha(file)==t['sha'] and t['items']==[v[0][0] for v in rr]
        return t
    tmp=file.with_suffix('.part');good=[];errors=[];examples=0
    with gzip.open(tmp,'xb',compresslevel=3)as z:
        for x in rr:
            try:
                out=one(x)
                z.write(orjson.dumps(out)+b'\n');good.append(out[0]);examples+=len(out[-1])
            except Exception as e:
                import traceback
                errors.append([x[0][0],traceback.format_exc()[-480:]])
    with tmp.open('ab')as f:f.flush();os.fsync(f.fileno())
    tmp.rename(file)
    item=dict(id=i,items=[v[0][0]for v in rr],ok=good,exceptions=errors,stored=attrs(long(file))[4],examples=examples,sha=sha(file))
    seal(index,item)
    return item
def run(lab,workers):
    import nbase
    assert lab in ('dry','reduce')
    nbase.checktime(7200)
    start=time.monotonic()
    folder=S/lab;folder.mkdir(exist_ok=True)
    vals=[v for k,v in get(S/'possible.gz').items() if v[2]=='por']
    if lab=='dry':
        vals=[x for tag in TAGS for x in [t for t in vals if t[3][0]==tag][:3]]
    bundles=[vals[i:i+32]for i in range(0,len(vals),32)]
    results=[];samples=[]
    with ProcessPoolExecutor(int(workers))as pool:
        for future in as_completed([pool.submit(group,(lab,i,v))for i,v in enumerate(bundles)]):
            out=future.result();results.append(out);n=len(results)
            if out['exceptions'] and n<=3:print(out['exceptions'][0],flush=True)
            if n%20==1:
                samples.append(nbase.guard(3e9))
                print('progress',n,len(bundles),round(time.monotonic()-start,1),sum(z['stored']for z in results),sum(len(z['exceptions'])for z in results),flush=True)
    ret=dict(inputs=sha(S/'possible.gz'),code=sha(Path(__file__)),files=[sha(folder/f'{i:05d}.json')for i in range(len(results))],
      initial=sum(v[0][5]for v in vals),total=sum(t['stored']for t in results),n=sum(len(t['ok'])for t in results),examples=sum(t['examples'] for t in results),
      errors=sum(len(t['exceptions'])for t in results),stop=now(),seconds=time.monotonic()-start,samples=samples)
    print({k:v for k,v in ret.items()if k not in ('files','samples')})
    if lab!='dry' or not ret['errors']:seal(folder/'done.json',ret)
if __name__=='__main__':run(*sys.argv[1:])
