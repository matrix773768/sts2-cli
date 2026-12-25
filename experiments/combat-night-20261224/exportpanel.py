"""Export only eligible bindings. No trajectory labels or search results in the sampling frame."""
from nengine import *
from od_ids import canon
sys.path.insert(0,str(D/'handoff/tools'))
import expand_panel as ep
from concurrent.futures import ProcessPoolExecutor
FRESH=PROTO['source']
ROSTER=T/'roles.gz'
def lineup(role):
    assert role in ['fixed_development','late_roots_only']
    assert fh(ROSTER)==PROTO['sha_roles']
    if role=='late_roots_only':assert (T/'root-freeze.json').exists()
    return {i:(seed,world,low) for _,i,seed,world,low in read(ROSTER)[role]}
def source(role):
    pick=lineup(role)
    assert fh(U/'snapshots/fresh.gz')==FRESH
    meta=read(U/'snapshots/fresh.gz');assert meta['roles']==['training']
    verified=[];prev=None;count=0;out={}
    donors={tuple(ref):i for i,ref in enumerate(meta['worlds'])}
    for j,v in enumerate(meta['blocks']):
        f=U/v['path']
        assert fh(f)==v['hash'] and f.stat().st_size==v['size']
        b=read(f)
        assert b['offset']==count and b['role']=='training' and b['parent']==(prev or b['root'])
        prev=v['hash'];count+=len(b['records'])
        for t,r in enumerate(b['records']):
            assert bool(r['ok'])==((j,t) in donors)
            if not r['ok']:continue
            i=donors[(j,t)]
            if i not in pick:continue
            seed,world,low=pick[i];v0,arm,name,dig,size=r['ref'][:5]
            assert seed==r['seed']==v0 and arm=='L' and name==f'training/{seed}-L.gz'
            c=canon(seed);assert (c['master'],c['low32'])==(world,low)
            out[world]=['od1-fresh',i,seed,name,dig,size]
    assert len(out)==len(pick)
    return out
def main_source():
    pool=source('fixed_development')
    roles=read(ROSTER)['prior_development'];by={i:(s,m)for tag,i,s,m,_ in roles if tag=='fight'}
    for n in sorted({i for i,j in deepmap()}):
        s,m=by[n];z=read(DEEP/f'runs/supplyfight/index/{n}.gz')
        assert s==z['seed'] and m not in pool
        ref=z['arms'][z['donor']]['artifact']
        pool[m]=['deep1',n,s,ref['path'],ref['hash'],ref['size']]
    return pool
def getdata(x):
    name,i,seed,file,digest,size=x
    f=U/file if name=='od1-fresh' else DEEP/'runs/supplyfight'/file
    data=f.read_bytes()
    assert len(data)==size and sha(data)==digest
    q=orjson.loads(gzip.decompress(data) if name=='od1-fresh' else brotli.decompress(data))
    assert q['verified'] and q['verification']=='FULL' and q['seed']==q['world']['world']==seed
    return q
def key(m,j,x,b):
    # The immutable tape hash and source version fix the state and original RNG. Payload not a policy input.
    return sig([m,j,x[:2],x[4],b['hash'],len(b['prefix']),b['public'],b['entry'],b['enc'],b['room'],b['floor'],
                PROTO['executable']['sha256'] if x[0]=='deep1' else FRESH])
def bound(m,x,j,a):
    b=poentry.encounter(a,j)
    return dict(origin=x[0],world_key=m,j=str(j),act=str(b['act']),room=b['room'],enc=b['enc'],
                entry_key=key(m,j,x,b),source_ref=('d:' if x[0]=='deep1' else 'o:')+str(x[1]),
                deep_i=str(deep_index()[x[1],j]) if x[0]=='deep1' else '')
@lru_cache(1)
def deep_index():return {tuple(x):j for j,x in enumerate(deepmap())}
def process(job):
    m,x=job;a=getdata(x);w=a['world'];out=[];skip=0;other=0;arrival=Counter()
    assert len(w['tape'])==w['steps']
    for j,(f,e) in enumerate(zip(w['settled'],w['ov_fights'],strict=True)):
        if x[0]=='deep1' and (x[1],j) not in deep_index():
            other+=1;continue
        if f['room']=='Special':skip+=1;continue
        assert f['enc']==e['enc'] and f['floor']==e['floor'] and e['step']==f['entry_step']
        assert f['entry']>0 and e['entry']['hp']>0 and e['room']==f['room']
        # Public arrival precedes on-entry triggers (e.g. Blood Vial). Use actual entry at the first combat board.
        arrival[str(f['entry']-e['entry']['hp'])]+=1
        assert (str(e['entry']['act']),f['room']) in ep.CELLS
        assert all(w['tape'][s]==i for s,i,z in f['actions'])
        row=bound(m,x,j,a)
        out.append(row)
    return out,skip,other,arrival
def histogram(rows):
    return sorted([[a,k,e,n] for (a,k,e),n in Counter((z['act'],z['room'],z['enc'])for z in rows).items()])
def run(tag,workers='3'):
    checktime(3600);guard(1e9)
    folder=T/'pool'/tag;assert not folder.exists()
    start=now();pool=main_source()
    h=put(folder/'map.gz',pool)
    print('donors',len(pool),h,flush=True)
    sums=Counter();freq=Counter();delta=Counter()
    out=folder/'eligible.csv'
    with out.open('x',encoding='utf-8-sig',newline='') as f, ProcessPoolExecutor(int(workers)) as procs:
        wr=csv.DictWriter(f,fieldnames=ep.FIELDS);wr.writeheader()
        for j,(a,sk,other,arr) in enumerate(procs.map(process,pool.items(),chunksize=16)):
            delta.update(arr);wr.writerows(a);sums.update(dict(excluded_special=sk,old_not_on_list=other))
            for z in a:
                freq[z['act'],z['room'],z['enc']]+=1;sums[z['origin']]+=1
            if j%2000==0:guard(5e8);print(now(),j,sums,flush=True)
        f.flush();os.fsync(f.fileno())
    assert sums['deep1']==1024
    rows=ep.plan(out);dest=folder/'bound-v12';ep.write(dest,rows)
    assert len(rows)==32768 and list(ep.read(dest/'replay-order.csv'))==sorted(list(ep.read(dest/'bound-32768.csv')),
                       key=lambda r:(r['world_key'],int(r['j'])))
    files={p.name:fh(p) for p in dest.iterdir()}
    put(folder/'done.json',dict(start=start,stop=now(),scanned=len(pool),donors=h,eligible=fh(out),files=files,
        coverage=sums,arrival_to_entry=delta,eligible_hist=sorted([*k,v]for k,v in freq.items()),
        tiers={str(i):histogram(rows[:i])for i in ep.TIERS},source=FRESH,code=fh(Path(__file__))))
    print(now(),sums,files['bound-32768.csv'])
def roster(tag,n):
    f=T/'pool'/tag;a=read(f/'done.json')
    assert fh(f/'map.gz')==a['donors'] and n in ep.TIERS
    src=f/f'bound-v12/bound-{n}.csv';assert fh(src)==a['files'][src.name]
    return read(f/'map.gz'),list(ep.read(src))
