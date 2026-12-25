"""Billing, cache and grouped FULL fixed fights. Only donor prefixes are shared.
Commands are in USAGE.md. No natural start code path and no ability to promote a strategy."""
from nmenu import *
import exportpanel as xp
import multiprocessing as mp,collections,faulthandler
from concurrent.futures import ProcessPoolExecutor,wait,FIRST_COMPLETED
import nightjob
from od_ids import canon
BP=T/'fixed'
UID='fixed-panel/3/full'
def runtime(build):
    p=R/'configs/rep-battle-official.json'
    refs=read(p)
    dep=[refs['jb'],refs['b40'],refs['engine'],*refs['outside'].values(),
         read(L/'combat-train-1/main/cold.json')['selection']['26121803-W40-TD']['ckpt'],
         read(L/'rep22-act2-0/native-query-v4/artifact.json')['act2_proof']['binary']]
    hashes={r['path']:fh(A/r['path']) for r in dep}
    assert all(hashes[r['path']]==r['sha256'] for r in dep)
    dirs=[E/s for s in ('combat-por-1-night','combat-por-2','combat-por-3','combat-order-1','combat-train-1',
            'outer-data-1','outer-bv-8','outer-deploy-1','outer-route-1','m1-rep-22-act2-0')]
    dirs.extend(R/'engine'/s for s in ('OuterRoute','ChanceRoute','ChanceStudy','ComboNight','CombatValue'))
    files={str(f.relative_to(R)):fh(f) for d in dirs for f in d.glob('*.py')}
    for f in [U/'build.json',Q/'protocol.json',DEEP/'protocol.json',L/'combat-order-1/main/closed.json',
              L/'combat-order-1/main/final.json',p, H/'exportpanel.py',H/'nmenu.py',H/'nightfixed.py']:
        files[f.relative_to(W).as_posix()]=fh(f)
    return dict(schema=UID,exe=binary(build),api=src(),engines=sig(files),weights=hashes,rule='native A B2-NBC offset and paired keys; actual FULL',native_base=BASE)
def ident(r,arm):
    return sig([UID,r,arm])
def cacheid(row,h):
    return sig([row['entry_key'],row['source_ref'],row['world_key'],h])
def group_path(p,n):
    return p/'receipts'/n[:2]/(n+'.gz')
def provenance(p):
    meta=read(p/'done.gz');cfg=read(p/'spec.json')
    assert fh(p/'spec.json')==meta['spec']
    return meta,cfg
def reports(p):
    meta,cfg=provenance(p)
    for m,h in meta['groups'].items():
        f=group_path(p,m);assert fh(f)==h
        yield read(f)
def history(p):
    ok=read(p/'verified.json')
    assert ok['done']==fh(p/'done.gz')
    meta,cfg=provenance(p)
    assert ok['results']==fh(p/'matrix.gz')
    d=read(p/'matrix.gz')
    return [a for a in d if a.get('full')]
def summary(a,b):
    w=a['world'];rs=a['result']
    if a['status']=='ActionLimit':return dict(full=False,reason='ActionLimit',steps=w['steps'])
    f,=w['settled'];assert a['verified'] and a['verification']=='FULL'
    h=w['nrestore'];assert h[0]<=len(b['prefix'])
    assert a['proof']['actual'] and a['proof']['outside'] and f['entry']==b['entry']
    assert f['win']==(f['hp']>0)==(a['status']!='Death')
    logs=w['search_log'];pr=w['por'];c=pr['cHead']
    moved=sum(v['stats']['steps']for v in logs)
    plan=[x['nplan']for x in logs if 'nplan'in x]
    rem=sum(int('ntie'in x)for x in logs)
    t=a['proof']['counts'];extra=a['proof']['extra']
    assert t.get('b_submitted',0)==t['b_passed'] and t.get('c_submitted',0)==t['c_passed']
    assert extra['submitted']==extra['passed']
    return dict(full=True,loss=f['entry']-max(0,f['hp']),end=f['hp'],win=int(f['win']),drink=f['potions'],
       cost=a['policy_ns'],cpu=a['cpu'],wall=a['wall'],service=a['service_s'],restore=h,source_steps=len(b['prefix']),
       enc=b['enc'],tape=sig(w['tape']),decisions=len(logs),actions=w['steps'],steps=moved,tie=rem,
       reached=sum(v['scope']=='used' for v in plan),proposed=sum(v['counter']['sent']for v in plan),
       accepted=sum(v['counter']['matched']for v in plan),invalid=sum(v['stats']['invalid']for v in logs),
       b=t['b_passed'],c=t['c_passed'],d=extra['passed'],crows=sum(v for k,v in c.items() if k.endswith('/batch')),
       ccalls=sum(v for k,v in c.items() if k.endswith('/calls')),trace=sig(a['proof']['trace']),
       boundary=sig(a['proof']['boundary']))
def init(path,slots,mask):
    global folder,config
    folder=path;config=read(folder/'spec.json')
    faulthandler.enable();boot(folder,slots,mask)
    put(path/'ready'/str(lab.slot),dict(pid=os.getpid(),at=now()))
def handshake():
    time.sleep(.12);return os.getpid()
def branch_order(row,armset):
    # Independent within-fight order. Only original donor prefixes cross arm boundaries.
    return sorted(armset,key=lambda a:sig(['fixed-order',a,row['entry_key']]))
def generate(job):
    m,x,assignments=job
    assert not (HOME/'stop.json').exists()
    start=clock();guard(500e6)
    a=xp.getdata(x)
    assert canon(a['seed'])['master']==m
    originals={};items=[];seen=None;executed=0
    for row,arms in sorted(assignments,key=lambda r:int(r[0]['j'])):
        j=int(row['j']);rank=int(row['rank'])
        rr=xp.bound(m,x,j,a)
        assert all(row[k]==v for k,v in rr.items())
        b=poentry.encounter(a,j)
        entry=row['entry_key'];key=config['contracts']
        originals[entry]=dict(prefix=sig(b['prefix']),seed=b['seed'],donor_win=b['expected']['win'],steps=len(b['prefix']),arrival=b['public']['hp'],
            public=sig(b['public']),hp=b['entry'],j=j,boss=b['boss'],floor=b['floor'],ref=row['source_ref'],marker=row['stratum'])
        for idx,name in enumerate(branch_order(row,arms)):
            guard()
            c=config['arms'][name]
            w=battle(b,c)
            z=summary(w,b)
            if z['full']:
                assert z['restore'][0]==(seen or 0),(rank,seen,z['restore'])
                seen=z['source_steps'];executed+=1
            else:seen=len(b['prefix'])
            info=dict(key=cacheid(row,key[name]),contract=key[name],rank=rank,entry=entry,master=m,arm=name,origin=row['origin'],
                      cell=f"{row['act']}.{row['room']}",j=j,seed=b['seed'],order=idx,donor_win=b['expected']['win'],stratum=row['stratum'],entry_hp=b['entry'],**z)
            items.append(dict(info=info,ticket=w))
    report=dict(master=m,source=x,inputs=originals,items=items,slot=lab.slot,service=clock()-start)
    checksum=put(group_path(folder,m),report)
    return m,checksum,len(items),executed,clock()-start
def indexes(root,tags):
    out={}
    for tag in tags:
        p=cache_source(root,tag)
        for v in history(p):
            w=out.get(v['key'])
            if w:assert w['tape']==v['tape'] and w['loss']==v['loss']
            out[v['key']]=v
    return out
def cache_source(root,tag):
    assert tag.isalnum()
    return root/tag if (root/tag).is_dir() else BP/tag
def partition(pool,rows,keys,index):
    plans=defaultdict(list);hit={};total=Counter()
    for row in rows:
        m=row['world_key'];required=[]
        for name,v in keys.items():
            key=cacheid(row,v)
            if key in index:
                f=index[key]
                assert f['contract']==v and f['entry']==row['entry_key'] and f['master']==m and f['rank']==int(row['rank'])
                hit[key]=dict(f,arm=name)
            else:required.append(name);total[name]+=1
        if required:plans[m].append((row,required))
    jobs=[(m,pool[m],plans[m])for m in sorted(plans)]
    return jobs,hit,total
def run(tag,build,size,slots,mask,arms,prior='-',reserve='1500',resume='0',*,base=BP,user=None):
    n,k,p,r=map(int,(size,slots,mask,reserve));assert k in range(1,17) and p in (6,0)
    if base==BP:checktime(r)
    assert tag.isalnum()
    plans={x:policy(x)|dict(nshare=True) for x in arms.split(',')}
    assert len(plans)>=1 and len(plans)==len(arms.split(','))
    if user:
        for key,item in user.items():
            assert key.isalnum() and item.get('identity') and not set(item)&{'tx_force','tx_key','ncut','nframes','ndetail','trace1'}
            assert item['cap'] in range(8,3073) and all(item[t]==P[t] for t in P if t!='cap')
            plans[key]=dict(item,nshare=True)
    folder=base/tag
    a=runtime(build);keys={x:ident(a,v)for x,v in plans.items()}
    assert len(set(keys.values()))==len(plans)
    pool,rows=xp.roster('b2',n)
    bind=read(T/'pool/b2/verified.json')
    assert bind['sha']==fh(T/'pool/b2/done.json') and bind['count']['indexed']==32768
    refs=[] if prior=='-' else prior.split(',')
    history=indexes(base,refs)
    jobs,hit,bill=partition(pool,rows,keys,history)
    guard(1.6e9+sum(bill.values())*110000)
    desc=dict(runtime=a,arms=plans,contracts=keys,count=n,workers=k,mask=p,refs=refs,schedule=sig(jobs),entry_manifest=sig(rows),
              cached=len(hit),miss=bill,order='ascending world, battle index, then hash of arm with entry ID',
              program=build,admit='FULL only',donors=len({x['world_key']for x in rows}),inputs=fh(T/'pool/b2/verified.json'))
    if resume=='0':
        prepare(folder,build,'fixed multi-fight; no restarts, no source actions are overridden before entry')
        put(folder/'spec.json',desc);put(folder/'hits.gz',hit)
    else:
        assert resume=='1' and not (folder/'done.gz').exists() and read(folder/'spec.json')==desc
        assert hit==read(folder/'hits.gz')
    print('LOCKED',tag,k,p,now(),bill,len(hit),len(jobs),flush=True)
    finished={};measured=valid=0;todo=[]
    for m,x,group in jobs:
        f=group_path(folder,m)
        if f.exists():
            assert resume=='1'
            z=read(f);assert z['master']==m and z['source']==x
            assert set(t['info']['key']for t in z['items'])=={cacheid(row,keys[name])for row,arms in group for name in arms}
            finished[m]=fh(f)
        else:todo.append((m,x,group))
    if finished:
        booked={row[0] for f in (folder/'meter').glob('*.gz')for row in read(f)['new']}
        assert booked.issubset(finished)
        lost=[]
        for m in sorted(set(finished)-booked):
            bundle=read(group_path(folder,m));records=bundle['items']
            lost.append([m,len(records),sum(int(y['info']['full'])for y in records),None,bundle['service'],None])
        if lost:
            put(folder/'meter'/f'{time.time_ns()}.gz',dict(new=lost,work=0,cpu=0,total=0,used=0,async_loss=True))
    t=clock();jobcpu=nightjob.accounting();warm=cpu=0;last=0;frames=[]
    exp=END if base==BP else float(os.environ['FIXED_FUTURE_END'])
    if todo:
        with ProcessPoolExecutor(k,initializer=init,initargs=(folder,mp.Value('i',0),p))as ex:
            pending=[ex.submit(handshake)for j in range(k*2)]
            for z in pending:z.result()
            start=clock();initcpu=nightjob.accounting()
            queue=iter(todo);futures=set();remaining=len(todo)
            while remaining:
                while len(futures)<min(k*2,remaining) and time.time()<exp-r and not (HOME/'stop.json').exists():
                    job=next(queue,None)
                    if job is None:break
                    futures.add(ex.submit(generate,job))
                if not futures:break
                done,futures=wait(futures,return_when=FIRST_COMPLETED)
                for z in done:
                    m,h,c,v,s=z.result()
                    measured+=c;valid+=v;finished[m]=h;remaining-=1
                    frames.append([m,c,round(clock()-start,5),s,round(nightjob.accounting()-initcpu,6)])
                if clock()-last>35 or not remaining:
                    last=clock()
                    print(tag,now(),len(finished),len(jobs),measured,valid,round(last-start,3),round(valid/(last-start),2),
                          round(guard()['free']/1e9,3),flush=True)
            warm=clock()-start;cpu=nightjob.accounting()-initcpu
    end=clock()-t;used=nightjob.accounting()-jobcpu
    put(folder/'meter'/f'{time.time_ns()}.gz',dict(new=frames,work=warm,cpu=cpu,total=end,used=used))
    if len(finished)<len(jobs):
        print('PAUSED',len(finished),len(jobs));return
    put(folder/'done.gz',dict(hit=fh(folder/'hits.gz'),groups=finished,at=now(),spec=fh(folder/'spec.json'),
             costs={p.name:fh(p)for p in (folder/'meter').glob('*.gz')}))
    print(tag,'DONE',len(finished),now(),warm,cpu,end,used)
