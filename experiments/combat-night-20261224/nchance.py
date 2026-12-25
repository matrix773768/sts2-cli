"""Same root interventions with original public draw barriers and *keyed* FULL proof.
The evaluation key is used only by the physical environment and its second executable.
The action already exists in an older, closed, condition-independent root menu.
"""
from rootpanel import *
import re
sys.path.append(str(E/'combat-deep-1'))
import deepnative
KEXE='b1885a8a8cc8218d43ce1a158b12cde97118d7d2d4be33ead3dbad341690a802'
CH=T/'chance'
def verifier():
    m=read(base.TARGET/'build/key2/meta.json')['binary']
    assert m['hash']==KEXE and fh(A/m['path'])==KEXE
    assert deepnative.TARGET==base.TARGET and deepnative.polab is lab
    deepnative.proofkey()
def boot_key(path,slots,mask):
    global current
    current=path;faulthandler.enable();boot(path,slots,mask)
    verifier()
    put(path/'ready'/str(lab.slot),dict(pid=os.getpid(),at=now(),verifier=KEXE))
def menus(tag,i):
    folder=ROOT/tag;a=read(folder/'roster.gz')[i]
    f=stream(folder,i);z=read(f);d=read(folder/'done.gz');assert fh(f)==d['files'][str(i)][0] and sig(a)==z['ticket']
    assert a['master'] not in {q[3]for q in read(T/'roles.gz')['late_roots_only']}
    return a,z
def planned(z):
    return z['outcomes'][z['chosen']][0]if z['chosen']is not None else [z['lead']]
def definition(tag,i,paths):
    row,d=menus(tag,i);y=d['data'];pub=d['pub']
    assert d['force'] is not None
    data={}
    for label,path in paths.items():
        seq=planned(y[path]) if type(path)==str else list(path)
        way=None
        for name,v in y.items():
            for j,r in enumerate(v['reveals']):
                if r[0]==seq:way=dict(origin=name,kind=r[1],card=r[4],index=j,table='reveals')
            for j,r in enumerate(v['outcomes']):
                if r[0]==seq:way=dict(origin=name,kind=r[1],index=j,table='outcomes')
        if not way:
            assert type(path)==str and seq==[y[path]['lead']]
            way=dict(origin=path,kind='single',table='lead')
        data[label]=dict(path=seq,witness=way)
    return dict(root=tag,i=i,row=row,pub=pub,force=d['force'],paths=data)
def plan(kind):
    if kind in ('draw','smoke','short'):
        x=[definition('joint1',20,dict(P='P',draw=[0],after_hit=[4,0])),
           definition('joint1',71,dict(P='P',one=[1],hold=[3,2,2])),
           definition('joint1',167,dict(P='P',hold=[0,0,1],after_hit=[1,3]))]
    elif kind=='example':
        x=[definition('joint1',i,dict(P='P',W='W',joint='N192m4'))for i in (161,833,931)]
    else:raise ValueError(kind)
    return x
def key(kind,source,index,k):
    return int(sig(['COMBAT-PLAN-1','conditional',kind,source,index,k])[:15],16)
def keyed(b,tape,seq,k,obs=None,frames=True,more=None):
    # No index-dependent modifications to internal B/C/D prices.
    cfg=dict(P,tx_key=k,tx_at=len(tape),tx_force=tape+seq,tx_offset=len(b['prefix']),nframes=frames)
    if more:cfg.update(more)
    a=orjson.loads(lab.encode(poentry.battle(b,cfg)))
    if not a['verified']:
        assert a['status']=='ActionLimit'
        return a
    w=a['world']
    assert a['verification']=='FULL' and w['tape'][:len(tape)+len(seq)]==tape+seq
    assert w['por']['paid'][7][0]==len(tape)+len(seq)
    z=w['depth']['root']
    if obs:
        assert z[:3]==[obs['board'],obs['legal'],obs['masked']]
    if w['search_log']:assert w['search_log'][0]['step']==len(tape)+len(seq)
    if frames:
        f,=[x for x in w['night']if x['step']==len(tape)]
        if obs:assert f==obs
    return a
def bundle(job):
    spec,k,kind=job
    i=spec['i'];source=spec['root'];time0=clock()
    checktime(1800)
    b,tape=restore(spec['row']);assert tape==spec['force']
    code=key(kind,source,i,k);out=[];orig=None
    groups=defaultdict(list)
    for label,item in spec['paths'].items():groups[tuple(item['path'])].append(label)
    for seq,labels in sorted(groups.items(),key=lambda x:sig([k,x[0]])):
        a=keyed(b,tape,list(seq),code,spec['pub'],True,dict(npoints=True))
        if a['verified']:
            r=a['world']['depth']['root']
            if orig is not None:assert r==orig
            orig=r
        out.append(dict(seq=seq,labels=labels,value=a))
    result=dict(id=i,j=k,key=code,master=spec['row']['master'],ref=sig(spec),out=out,wall=clock()-time0)
    path=current/'raw'/f'{source}-{i}'/f'{k}.gz'
    val=put(path,result)
    return [path.relative_to(current).as_posix(),val,len(out),sum(int(x['value']['verified'])for x in out),clock()-time0]
def parallel(folder,workers,mask,initfn,fn,rows,limit=2000):
    n=workers;start=clock();cpu=accounting()
    with ProcessPoolExecutor(n,initializer=initfn,initargs=(folder,mp.Value('i',0),mask)) as ex:
        jobs=[ex.submit(warm,j)for j in range(n*2)]
        assert all(j.result()for j in jobs)
        while len(list((folder/'ready').glob('[0-9]*')))<n:
            time.sleep(.1);assert clock()-start<220
        active=clock();workcpu=accounting()
        jobs=[ex.submit(fn,t)for t in rows];receipts=[];last=0
        for job in as_completed(jobs):
            receipts.append(job.result())
            if not last or clock()-last>32:
                last=clock();print(now(),folder.name,len(receipts),len(rows),round(last-active,2),flush=True);checktime(limit)
        wall=clock()-active;net=accounting()-workcpu
    bill=dict(wall=wall,cpu=net,total=clock()-start,job=accounting()-cpu)
    return receipts,bill
def run(label,build,study,qty='4',slots='3',*args):
    workers,q=int(slots),int(qty);checktime(2400)
    assert label.isalnum() and 0<workers<=16
    folder=CH/label
    if study.startswith('plans_'):
        defs=read(CH/'frozen'/f'{study}.gz')
    else:defs=plan(study)
    assert len({(s['root'],s['i'])for s in defs})==len(defs)
    calls=[(s,j,study)for j in range(q)for s in defs]
    assert len({key(study,s['root'],s['i'],k)for s,k,_ in calls})==len(calls)
    prepare(folder,build,'paired keyed full replay')
    inputs=put(folder/'spec.gz',dict(roots=defs,domain=study,n=q,workers=workers,grade='FULL',verifier=KEXE,
          base=P,source=fh(Path(__file__)),build=build,code=fh(Path(deepnative.__file__))))
    rows,bill=parallel(folder,workers,0,boot_key,bundle,calls)
    h=put(folder/'done.gz',dict(files=sorted(rows),inputs=inputs,at=now(),bill=bill))
    print(label,now(),len(rows),sum(x[2]for x in rows),sum(x[3]for x in rows),h,bill)
