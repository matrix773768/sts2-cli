"""Fresh controlled A1 two-enemy campaigns. Assignment uses no simulation output."""
from lab import *
import orjson
U=W/'a1'
cells=[(7,a)for a in range(28)]+[(8,a)for a in (0,1,2,4,7,10,22)]
span=60;nb=12
def groups():
    used=set()
    top=R.parent/'sts2-assets/experiment-logs'
    for k in range(1,5):
        p=top/f'combat-optimal-{k}/run01/design.json'
        if p.is_file():
            for x in read(p).values():
                if isinstance(x,list):used.update(y[0]for y in x if type(y)==list and y and type(y[0])==int)
    ids=sorted(set(range(61000,95000))-used,key=lambda k:hashlib.sha256(f'frontier2-dual-fresh-v1/{k}'.encode()).digest())
    return [ids[:span*nb],ids[span*nb:2*span*nb]]
def order():
    return [(z,i,a)for z in range(nb)for i,a in sorted(cells,key=lambda c:hashlib.sha256(f'f2-{z}-{c}'.encode()).digest())]
def tickets(pl,i,a,z):
    n=7 if i==7 else 19
    return [(s,s*2048+a*32+n)for s in pl[i-7][z*span:z*span+span]]
def tag(arm,z,i,a):return U/f'{arm}-{z:02}-{i}-{a:02}.gz'
def register():
    ready()
    pl=groups()
    U.mkdir(exist_ok=True)
    keys=[n for z,i,a in order() for _,n in tickets(pl,i,a,z)]
    assert len(keys)==len(set(keys))==len(cells)*span*nb and max(keys)<2**32
    dump(U/'plan.json',dict(utc=now(),list=pl,blocks=order(),sha=hashlib.sha256(orjson.dumps(keys)).hexdigest()))
    ref=R.parent/'sts2-assets/experiment-logs/combat-optimal-4/run01'
    lock('LOCK-FRESH',dict(cells=cells,n=span*nb,worlds=len(keys),size=span,batches=nb,mode='D21@13 vs live TREE10 v30/G1 on OP4 native lab. Secondary M21@13 and P. All original decks with strict controlled multi-target prices. Historical 532 are separate diagnostics. Same initial 64/80 with Burning Blood. Death settles to zero, separate wins and paid. No other potion/relic. Historical-combination replication under new controlled RNG. No claim about natural entry distributions.',
        primary='Equal cells of paired settled D21 - T; 95% percentile with 9999 resamples of master clusters within enemy independently; same master always kept together across 28 or 7 decks. Report risk in wins, deaths, costs and worst cells, pooled extra. Positive only if lower CI above zero and net wins nonnegative. A1 laboratory only, cannot replace hard native test. No selection on floor, hp, cards or outcome.',
        fallback='12 fixed blocks. If projected review cutoff (07:50 local) prevents completion, report largest consecutive complete prefix of 1/3/6/9 blocks and every unfinished slot separately. Do not choose by sign. A technical failure invalidates a whole-board claim unless repaired by replay of unchanged assignment and frozen policy. Historical P is supplementary if unavailable. No changes to either actor.',
        assets='U/plan.json drawn by deterministic independent permutation of unused OP4 lab masters below original historical pairing range, excluded known OPTIMAL design ids. Public mass determined by native draws.',
        schedule='Two T lanes initially while last two full policy graphs are running, then four at most. Physics checks in separate readers. Keep hard battle donors, held-out tests and previous archives untouched.'),
        [U/'plan.json',W/'duo2.exe',D/'LOCK-DUAL.json',D/'PAIRED.json',ref/'build/v1/lab.exe',ref/'design.json'])
def load():
    assert digest(U/'plan.json')==read(D/'LOCK-FRESH.json')['sha256']['combat-frontier-2/a1/plan.json']
    pl=read(U/'plan.json')
    assert pl['blocks']==[list(x)for x in order()] and pl['list']==groups()
    return pl['list']
def pack(p,arr,start):
    raw=orjson.dumps(arr,option=orjson.OPT_NON_STR_KEYS)
    with gzip.open(p,'xb',compresslevel=3)as f:f.write(raw)
    assert gzip.open(p).read()==raw
    dump(p.with_suffix('.ok'),dict(n=len(arr),sha=digest(p),wall=time.perf_counter()-start,end=now()))
def unpack(p):
    y=read(p.with_suffix('.ok'))
    assert y['sha']==digest(p)
    arr=orjson.loads(gzip.open(p).read())
    assert len(arr)==y['n']==span
    return arr
def assign(arm,lane,total):
    ready()
    pl=load()
    for j,(z,i,a)in enumerate(order()):
        if j%total!=lane:continue
        p=tag(arm,z,i,a)
        if p.with_suffix('.ok').is_file():
            assert digest(p)==read(p.with_suffix('.ok'))['sha']
            continue
        ready()
        print(arm,lane,z,i,a,now(),round(free()/1e9,2),flush=True)
        yield p,i,a,tickets(pl,i,a,z)
def run_t(lane,total):
    from tlink import ma,Live,verify
    from contextlib import closing
    verify()
    with closing(ma.E58())as h,closing(Live(4))as o:
        old=h.p
        h.p=o
        for p,i,a,pairs in assign('T',lane,total):
            values=[];start=time.perf_counter()
            for s,n in pairs:
                ready(False)
                y=h.quote(dict(seed=n))
                values.append([s,n,y])
                if 'error'in y or 'pass_to_native'in y:
                    print('unresolved',p.name,len(values),str(y.get('error',y.get('pass_to_native')))[:160],flush=True)
            pack(p,values,start)
        h.p=old
if __name__=='__main__':
    if sys.argv[1]=='register':register()
    else:run_t(*map(int,sys.argv[1:]))
