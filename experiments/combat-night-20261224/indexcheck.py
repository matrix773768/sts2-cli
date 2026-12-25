"""Independent panel reader: rederive quotas, entry IDs and native offsets without the exporter."""
from nbase import *
from od_ids import canon
import csv,brotli,io
from concurrent.futures import ProcessPoolExecutor
def rows(p):
    with p.open(encoding='utf-8-sig',newline='') as file:yield from csv.DictReader(file)
def digest(v):
    return hashlib.sha256(orjson.dumps(v,option=orjson.OPT_SORT_KEYS)).hexdigest()
def check(job):
    m,v,entries,versions=job
    source,i,seed,path,h,n=v
    assert canon(seed)['master']==m
    if source=='od1-fresh':
        assert path==f'training/{seed}-L.gz'
        a=(U/path).read_bytes();q=orjson.loads(gzip.decompress(a));version=versions[0]
    else:
        z=DEEP/'runs/supplyfight';a=(z/path).read_bytes()
        q=orjson.loads(brotli.decompress(a));version=versions[1]
        head=read(z/f'index/{i}.gz')
        assert head['arms'][head['donor']]['artifact']['hash']==h and head['seed']==seed
    assert n==len(a) and hashlib.sha256(a).hexdigest()==h and q['seed']==seed and q['verified'] and q['verification']=='FULL'
    w=q['world'];t=w['tape'];assert w['steps']==len(t)
    cost=pos=extra=loss=0
    for r in entries:
        j=int(r['j']);f=w['settled'][j];y=w['ov_fights'][j];e=y['entry']
        assert str(e['act'])==r['act'] and f['enc']==r['enc']==y['enc'] and f['room']==r['room']==y['room']
        before=y['step']
        assert before==f['entry_step'] and before>pos and all(t[a]==code for a,code,_ in f['actions'])
        ref=digest([m,j,[source,i],h,digest([seed,t[:before]]),before,e,f['entry'],r['enc'],r['room'],f['floor'],version])
        assert ref==r['entry_key'] and ('d:' if source=='deep1'else'o:')+str(i)==r['source_ref']
        pos=before;cost+=before;extra+=int(f['entry']!=e['hp'])
        loss+=int(not f['win'])
        if source=='deep1':assert f['win']
    return [pos,cost,extra,loss,len(entries)]
def run(tag,n):
    p=T/'pool'/tag
    b=p/'bound-v12'
    ep=read(p/'done.json')
    assert ep['donors']==fh(p/'map.gz') and ep['eligible']==fh(p/'eligible.csv')
    m=read(p/'map.gz');z=read(T/'roles.gz')
    assert {k for k,v in m.items()if v[0]=='od1-fresh'}=={q[3]for q in z['fixed_development']}
    assert not set(m)&{q[3]for q in z['late_roots_only']}
    assert len(set(v[2]for v in m.values()))==len(set(canon(v[2])['low32']for v in m.values()))==len(m)
    idx=read(b/'index.json')
    for name,v in ep['files'].items():assert fh(b/name)==v
    allrows=list(rows(b/'bound-32768.csv'))
    assert len(set(v['entry_key']for v in allrows))==len(set((v['world_key'],v['j'])for v in allrows))==32768
    for x in (128,512,1024,2048,4096,8192,16384,32768):
        piece=allrows[:x];doc=idx[str(x)]
        assert piece==list(rows(b/f'bound-{x}.csv')) and doc['sha256']==fh(b/f'bound-{x}.csv')
        assert len({r['world_key'] for r in piece})==doc['donors']
        assert Counter((r['act'],r['room']) for r in piece)=={(a,k):x//8 for a in '12' for k in ('Weak','Normal','Elite','Boss')}
        if x<2048:
            for r,v in zip(piece,rows(D/f'handoff/panel/fixed-{x}.csv'),strict=True):
                assert r['deep_i']==v['i'] and int(v['ancestor'])==m[r['world_key']][1] and r['origin']=='deep1'
                assert all(r[k]==v[k]for k in ('j','act','room','enc','rank','stratum'))
    # Independent direct global sort (world hash, world, key hash), then project each stratum.
    def sh(s):return hashlib.sha256(s.encode()).digest()
    ranks={k:sh('panel12-world|'+k)for k in m}
    cells=defaultdict(list);freq=Counter();selected=Counter();pairs=set();ids=set()
    for r in rows(p/'eligible.csv'):
        a=r['act'],r['room'];q=r['world_key'];j=r['j'];y=r['entry_key']
        assert q in m and (q,j) not in pairs and y not in ids
        pairs.add((q,j));ids.add(y);freq[(*a,r['enc'])]+=1
        if r['origin']=='od1-fresh':cells[a].append((ranks[q],q,sh(y),y))
    members=[]
    for key,group in cells.items():
        new=[r['entry_key'] for r in allrows[1024:] if (r['act'],r['room'])==key]
        assert len(new)==3968 and new==[z[3]for z in sorted(group)[:3968]]
    assert len(cells)==8 and len(ids)==sum(freq.values())
    assert ep['eligible_hist']==sorted([[*k,v] for k,v in freq.items()])
    del pairs,ids,cells
    by=defaultdict(list);sources=defaultdict(set)
    assert sorted(allrows,key=lambda r:(r['world_key'],int(r['j'])))==list(rows(b/'replay-order.csv'))
    for i,r in enumerate(allrows):
        assert int(r['rank'])==i+1
        selected[r['act'],r['room'],r['enc']]+=1
        sources[r['act'],r['room']].add(r['world_key'])
        by[r['world_key']].append(r)
    versions=[fh(U/'snapshots/fresh.gz'),read(DEEP/'protocol.json')['build']['sha256']]
    jobs=[(k,m[k],sorted(v,key=lambda r:int(r['j'])),versions)for k,v in by.items()]
    with ProcessPoolExecutor(int(n)) as procs:
        qty=[]
        for j,t in enumerate(procs.map(check,jobs,chunksize=8)):
            qty.append(t)
            if j%1000==0:print(now(),j,len(jobs),guard()['free'],flush=True)
    ct=dict(zip(['single_prefix','summed_prefix','on_entry_hp_change','loss_entries','indexed'],map(sum,zip(*qty))))
    assert ct['indexed']==32768
    put(p/'verified.json',dict(time=now(),sha=fh(p/'done.json'),count=ct,coverage=sorted([*k,v,selected[k]]for k,v in freq.items()),
        keys={'.'.join(k):len(v)for k,v in sources.items()},unique=len(by),verifier=fh(Path(__file__))))
    print(now(),ct)
if __name__=='__main__':run(*sys.argv[1:])
