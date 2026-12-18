"""Reconstruct public observations for certified OS1 physical tapes. No policy search."""
from library import *
from rp_trace import Trace,B
from concurrent.futures import ProcessPoolExecutor
from multiprocessing.util import Finalize
import gc
PARENT=X/'design/os1.json'
def verify(w,x):
    e=x['end'];met=w['metrics'];a=x['fights']
    assert x['count']==w['fights'] and x['death']==(w['status']=='Death')
    assert [e[k] for k in ('act','floor','hp')]==w['ending']
    assert [e[k] for k in ('gold','max','hp')]==[met['gold'],met['max_hp'],met['terminal_hp']]
    assert len(e['potions'])==met['potions_left']
    assert sorted([[v['kind'],v['level']] for v in e['deck']])==w['deck']
    assert [r[0] for r in e['relics']]==w['relics']
    assert [[f['boss'],f['entry'],f['permanent']] for f in a if f['boss']]==[r for r in w['boss'] if r[0]>=2]
    assert Counter(room_group(f['room']).lower() for f in a)==Counter({k[3:]:v for k,v in met.items() if k in ('a2_ordinary','a2_elite','a2_boss','a2_special')})
    obs=[r for r in w['ordinary'] if r[0]==2]
    for f,row in zip((f for f in a if room_group(f['room'])=='Ordinary'),obs,strict=True):
        loss=max(0,f['entry']-f['hp'])
        assert row==[2,f['enc'],loss/f['before'][0],loss,int(not f['win']),f['entry']/f['before'][0],f['floor']]
    assert met['clear2']==int(w['status']=='Boss2Clear') and sum(1 for f in a if f['boss'])==met.get('reach2',0)
    if met['clear2']:assert a and a[-1]['win'] and a[-1]['boss']==2
    for f in a:
        assert all(w['tape'][k]==raw for k,raw,name in f['actions'])
def check(w,r):
    v=w['verified'];met=w['metrics_search']
    assert r['digest']==v['digest'] and w['full'] and w['resolved'] and met is not None
    assert w['status'] in ('Death','Boss2Clear') and r['metrics']==w['metrics']
    rejected=Counter(t[0] for t in v['rejected'])
    for k in ('b','c'):
        short=v['tapes'][k+'_receipts']
        n=sum(len(t[2]) for t in short)
        assert n==v['counts'].get(k+'_passed',0)==met.get(k+'_verified',0)
        assert n+rejected[k+'_receipts']==met.get(k+'_samples',0)
        assert all(0<=t[0]<len(w['tape']) for t in short)
    assert all(w['tape'][t[0]]==t[5] for t in w['choices'])
def load(name,rec,row,spec):
    s,rhash,phash=rec
    root=OS1/'panels'/name
    f=root/f'{s}.receipt.json'
    b=f.read_bytes();assert sha256(b).hexdigest()==rhash
    r=orjson.loads(b)
    assert r['file']['sha256']==phash==row['fingerprint'] and r['spec']==spec
    f=root/f'{s}.json.gz'
    assert ASSET/r['file']['path']==f
    b=f.read_bytes()
    assert len(b)==r['file']['bytes'] and sha256(b).hexdigest()==phash
    packet=orjson.loads(gzip.decompress(b))
    w,=packet['worlds']
    assert s==packet['seed']==w['seed']==r['seed']==row['seed']
    assert packet['spec']==spec and r['status']==w['status']==row['status']
    assert r['full']==w['full']==row['full'] and r['effective']==w['resolved']==row['ok']
    if row['ok']:
        check(w,r)
        assert row['tape']==sig(w['tape']) and row['steps']==len(w['tape'])
    return w
def batch(item):
    gate(1600000000)
    at=time.perf_counter();replay=0
    group,number,tasks=item
    dest=X/'shards'/group/str(number).zfill(5)
    if (dest/'ready.json').exists():return pin(dest/'ready.json')
    gc.collect();gc.disable()
    wr=Writer();prev={};ex=[]
    for name,rec,row,spec in tasks:
        s=rec[0]
        w=load(name,rec,row,spec)
        parent=len(wr.parent)
        wr.parent.append([s,name,*rec[1:],w['status'],row.get('tape')])
        if not row['ok']:
            ex.append([parent,'unresolved']);continue
        key=(s,row['tape'])
        if key in prev:
            ex.append([parent,'same-tape',prev[key]])
            continue
        prev[key]=parent
        if not any(k in w['metrics'] for k in ('a2_ordinary','a2_elite','a2_special','a2_boss')) and not row['act1']:
            ex.append([parent,'no-act2']);continue
        tick=time.perf_counter()
        x=TR.run(s,w['tape']);verify(w,x)
        replay+=time.perf_counter()-tick
        for f in x['fights']:wr.add(s,name,split(s),f,parent)
    extra=dict(origin=ORIGIN,elapsed=time.perf_counter()-at,replay=replay,n=len(tasks),excluded=ex)
    return wr.save(dest,group,extra)
def init():
    global TR,ORIGIN
    ORIGIN=pin(PARENT)
    TR=Trace();Finalize(None,TR.close,exitpriority=20)
def groups(role):
    assert role in ('legacy','routes','diverse')
    a=read(PARENT);allowed=set(obj(open_pin(a['split']))['roles']['OS1'])
    manifest=read(open_pin(a['inventory']))['panels']
    tasks=defaultdict(list)
    for name,v in manifest.items():
        group='legacy' if name.endswith('-raw') else 'diverse' if name.startswith('dev-') else 'routes'
        if group!=role:continue
        record=obj(open_pin(v['audit']))
        refs=obj(open_pin(v['receipts']))
        p=read(open_pin(record['plan']));open_pin(record['result'])
        spec=p['spec']
        assert spec['name']==name and spec['mode']==('legacy' if group=='legacy' else 'eval')
        for s,rec,row in zip(p['seeds'],refs,record['rows'],strict=True):
            assert rec[0]==s==row['seed'] and s in allowed
            tasks[s].append((name,rec,row,spec))
    size={'legacy':96,'routes':40,'diverse':8}[role]
    order=sorted(tasks,key=lambda s:sig(['os1-recovery',role,s]))
    return [(role,i//size,sum([tasks[s] for s in order[i:i+size]],[])) for i in range(0,len(order),size)]
def run(role,n,workers):
    start=time.perf_counter();c=Counter();m=Counter()
    tasks=groups(role)[:n]
    print('ready',len(tasks),time.perf_counter()-start,flush=True)
    with ProcessPoolExecutor(workers,initializer=init) as pool:
        for i,ref in enumerate(pool.map(batch,tasks),1):
            v=read(open_pin(ref));c.update(v['counts']);m['allocated']+=v['extra']['n']
            m.update(x[1] for x in v['extra']['excluded'])
            if i%20==0 or i==1 or i==len(tasks):
                print(i,c,m,round(time.perf_counter()-start,2),free(),flush=True)
    if n>=1000:put(X/'ledger'/(role+'.json'),dict(counts=c,meta=m,batches=len(tasks),provenance=pin(PARENT)))
if __name__=='__main__':run(sys.argv[1],*map(int,sys.argv[2:]))
