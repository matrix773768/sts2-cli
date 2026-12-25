"""Frozen-ancestor same-position frontiers. Execution order is interleaved. No held-out data in development."""
from nmenu import *
import exportpanel as ep
import multiprocessing as mp, faulthandler
from concurrent.futures import ProcessPoolExecutor,as_completed
from nightjob import accounting
from od_ids import canon
import ctypes,collections
ROOT=T/'roots'
ROOMS=['Weak','Normal','Elite','Boss']
CELLS=[(a,r) for r in ROOMS for a in (1,2)]
def rootat(b):
    # Selection sees only the count of decision positions and the fight locator.
    if not b['expected']['actions']:return None
    return int(sig(['plan-1/pick/public-step',b['hash']])[:16],16)%len(b['expected']['actions'])
def item(m,b,i,j,force,step,key):
    return dict(master=m,seed=b['seed'],j=j,src=i,cell=f"{b['act']}.{b['room']}",enc=b['enc'],entry=locator(b),
                force=force,step=step,binding=key)
def historical():
    hist=read(R/'docs/combat-deep-1/first-difference.gz')
    c=Counter((q['base'],q['kind'])for q in hist if q['arm']=='Width')
    assert c['P','newEnd']==457 and c['Carry','newEnd']==420
    return sorted((q for q in hist if q['arm']=='Width' and q['base']=='P' and q['kind']=='newEnd'),key=lambda q:sig(['dev/fail',q['i']]))
@lru_cache(1)
def bounddeep():
    path=T/'pool/b2/reduced-deep.gz'
    if not path.exists():return None
    heads=read(path.parent/'reduced.json')
    assert fh(path)==heads['digest'] and heads['full']==fh(path.parent/'verified.json')
    return read(path)
def fixed(i):
    a=bounddeep()
    if a is None:return deep(i)
    b=a[i]
    assert b['idx']==deepmap()[i][1] and b['hash']==sig([b['seed'],b['prefix']])
    return b
def devplan(role,count):
    if role=='difficult':
        for r in historical()[:count]:
            i=r['i'];n=r['step'];b=fixed(i)
            q=from_deep('fight',i,'P')['world']['tape'][:n]
            assert sig(q)==r['prefix']
            yield item(canon(b['seed'])['master'],b,'d:'+str(i),b['idx'],q,n,locator(b))
    elif role.startswith('deep'):
        assert count<=1024
        offset=int(role[4:] or 0)
        for r in first(1024)[offset:offset+count]:
            i=int(r['i']);b=fixed(i);n=rootat(b)
            yield item(canon(b['seed'])['master'],b,'d:'+str(i),b['idx'],None,n,locator(b))
    elif role.startswith('extra'):
        offset=int(role[5:] or 0)+1024
        m,rows=ep.roster('b2',32768)
        for r in rows[offset:offset+count]:
            assert r['origin']=='od1-fresh'
            yield dict(master=r['world_key'],src=m[r['world_key']],j=int(r['j']),force=None,step='pick',binding=r['entry_key'],
                       cell=f"{r['act']}.{r['room']}",enc=r['enc'])
    else:raise ValueError(role)
def late(n):
    # Perform the draw after freezing, never look at scores when sampling or scheduling.
    assert n%8==0 and n<=8192
    seen=set();slices={key:collections.deque() for key in CELLS};reuse=defaultdict(list)
    m=ep.source('late_roots_only')
    for h,i,s,world,low in read(T/'roles.gz')['late_roots_only']:
        x=m[world];a=ep.getdata(x)
        for j,f in sorted(enumerate(a['world']['settled']),key=lambda q:sig([h,q[0]])):
            if f['room']=='Special':continue
            b=poentry.encounter(a,j);step=rootat(b);key=b['act'],b['room']
            slices[key].append(item(world,b,x,j,None,step,ep.key(world,j,x,b)))
    for _ in range(n//8):
        for k in CELLS:
            while slices[k] and slices[k][0]['master'] in seen:
                reuse[k].append(slices[k].popleft())
            row=slices[k].popleft() if slices[k] else reuse[k].pop(0)
            seen.add(row['master'])
            yield row
def restore(row):
    if type(row['src']) is str:
        b=fixed(int(row['src'][2:]))
        assert locator(b)==row['binding']
    else:
        a=ep.getdata(row['src'])
        b=poentry.encounter(a,row['j'])
        assert ep.key(row['master'],row['j'],row['src'],b)==row['binding']
    assert row['enc']==b['enc'] and row['j']==b['idx'] and row['master']==canon(b['seed'])['master']
    if 'entry' in row:assert locator(b)==row['entry']
    t=rootat(b) if row['step']=='pick' else row['step']
    return b,row['force'] if row['force'] is not None else condition(b,t) if t is not None else None
def order(names,i):
    # Balanced cyclic order, reversal on alternating complete blocks.
    a=names[::-1] if (i//len(names))%2 else names
    j=i%len(a)
    return a[j:]+a[:j]
def init(p,slots,mask):
    global folder
    folder=p;faulthandler.enable();boot(folder,slots,mask)
    put(p/'ready'/str(lab.slot),dict(pid=os.getpid(),at=now()))
def warm(dummy):
    time.sleep(.18);return os.getpid()
def stream(out,i):
    return out/'items'/f'{i//128:04d}'/f'{i}.gz'
def query(task):
    i,row,names,settings,detail=task
    start=clock();checktime(600);b,force=restore(row);h=locator(b);cfgs=order(names,i);results={}
    pub=None
    if force is not None:
        for name in cfgs:
            opts=dict(settings[name],nticks=True)
            if opts.pop('diagnosis',False):opts['nlink']=int(sig(['link-camera',i])[:15],16)+1
            if force:opts['tx_force']=force
            a=cut(b,opts)
            r=compact(a)
            learned=head(a).get('nplan',{}).get('mlp')
            if learned is not None:r['student']={k:v for k,v in learned.items() if k!='trace'}
            if opts.get('nlink'):
                r['witness']=head(a)['witness']
                assert len(r['witness'])==len(r['outcomes']) and all((i0 is not None)==(q[1]=='C')for i0,q in zip(r['witness'],r['outcomes']))
            key=head(a)['submission']['public']
            if pub is not None:assert key==pub
            else:pub=key
            results[name]=r
            if detail and i<detail:
                save(folder/'full',f'{i}-{name}',a)
    data=dict(id=i,locator=h,force=force,pub=pub,enc=b['enc'],ticket=sig(row),data=results,elapsed=clock()-start,order=cfgs,
        before=len(b['prefix']),slot=lab.slot,grade='search only; full combats independently certified')
    d=put(stream(folder,i),data)
    return i,d,round(clock()-start,4),[v['bill']['strategy']for v in results.values()]
def run(tag,build,role,count,slots,mask,names,flags='base',detail='0'):
    from nbase import guard
    checktime(1600);guard(3e9)
    path=ROOT/tag
    assert tag.isalnum() and not path.exists()
    names=names.split(',');assert len(set(names))==len(names)
    quota,n,p,keep=map(int,(count,slots,mask,detail))
    assert 1<=n<=16 and p in (0,6) and len(names)>=2
    cfg={s:policy(s) for s in names}
    if flags in ('front','detail'):
        for v in cfg.values():v.update(npoints=True,ndetail=(flags=='detail'))
    elif flags in ('link','lrecord'):
        for v in cfg.values():v.update(npoints=True,diagnosis=True,ndetail=flags=='lrecord')
    elif flags=='mirror':
        cfg[names[-1]].update(npoints=True,ndetail=True)
    else:assert flags=='base'
    if role=='late':
        lock=read(T/'root-freeze.json')
        assert lock['args']==[tag,build,role,count,slots,mask,','.join(names),flags,detail]
        assert lock['codes']==codes() and lock['exe']==binary(build)['sha256']
        roster=list(late(quota))
    else:
        roster=list(devplan(role,quota))
    assert len(roster)==quota and len(set((r['master'],r['j'])for r in roster))==quota
    assert not ({x['master']for x in roster}&{m for h,i,s,m,l in read(T/'roles.gz')['late_roots_only']}) or role=='late'
    prepare(path,build,'same visible root, strict cut before execution')
    h=put(path/'roster.gz',roster)
    put(path/'lock.json',dict(roster=h,order=names,cost='matched policy CPU; first root only. Excludes unplayed trajectory; includes prefix restore.',
        cfg=cfg,at=now(),n=n,p=p,size=quota,flags=flags,source=role,codes=codes(),build=build,detail=keep))
    start=clock();cpu=accounting();refs={};last=0
    with ProcessPoolExecutor(n,initializer=init,initargs=(path,mp.Value('i',0),p)) as ex:
        batch=[ex.submit(warm,j)for j in range(n*2)]
        assert all(t.result()for t in batch)
        while len(list((path/'ready').glob('[0-9]*')))<n:
            time.sleep(.2);assert clock()-start<240
        active=clock();workcpu=accounting()
        jobs=[ex.submit(query,(j,z,names,cfg,keep))for j,z in enumerate(roster)]
        for u in as_completed(jobs):
            i,d,t,price=u.result();refs[str(i)]=[d,t,price]
            if not last or clock()-last>24:
                last=clock();print(now(),tag,len(refs),quota,round(last-active,2),round(guard()['free']/1e9,2),flush=True)
        wall=clock()-active;net=accounting()-workcpu
    elapsed=clock()-start
    put(path/'done.gz',dict(files=refs,at=now(),lock=fh(path/'lock.json'),wall=wall,cpu=net,elapsed=elapsed,job=accounting()-cpu))
    print('DONE',tag,quota,len(names),round(wall,2),round(elapsed,2),round(net,2),now())
def codes():
    return {x:fh(H/x)for x in ('nmenu.py','nengine.py','rootpanel.py','exportpanel.py')}
