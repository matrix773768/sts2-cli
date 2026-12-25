from common25 import *
import faulthandler
ARMS={'P':('P',0),'N':('N2816m28',0),'R':('N2816m28',1),'C':('N2816m28',2),'RC':('N2816m28',3)}
def config(name,fight=False,extra=0,micro=0):
    parent,flags=ARMS[name]
    return dict(policy(parent),nticks=True,nshare=fight,kernel=flags|extra,micro=micro)
def arm(name,b,mode,extra=0,micro=0):
    cfg=config(name,mode=='fight',extra,micro)
    if mode=='fight':return battle(b,cfg)
    return cut(b,cfg)
def note(a):
    w=a['world'];p=w['por'];c=p['cHead'];logs=w['search_log']
    times=[sum(i)for i in zip(*(x[1]for x in p['roots']))]
    assert p['counts'][0]==0
    return dict(cpu=a['policy_ns'],wall=a['wall'],total=a['cpu'],service=a.get('service_s',a['wall']),
       restore=w.get('nrestore',[0,0])[1],roots=len(logs),moves=w.get('steps',0),native=sum(x['stats']['steps']for x in logs),
       candidates=sum(x['count']for x in logs),bounds=sum(x['stats']['chance']for x in logs),
       end=sum(x['stats']['terminal']for x in logs),reject=sum(x['stats']['invalid']for x in logs),
       paths=sum(x['stats']['attempts']for x in logs),dup=sum(x['stats']['duplicates']for x in logs),
       traces=sum(x['stats']['pending_visits']for x in logs),legal=sum(x['stats']['legal']for x in logs),
       proposal=sum(x['proposer'][0]for x in logs),cycles=sum(x['proposer'][1]for x in logs),
       generation=sum(x['generation_ns']for x in logs),times=times,
       ordering=sum(x[2][4]for x in p['roots']),conditional=sum(i[0]for i in p['paid'][5:]),
       crows=sum(v for k,v in c.items()if k.endswith('/batch')),cbatches=sum(v for k,v in c.items()if k.endswith('/calls')),
       lanes=a['lanes'],budget=sum(x['stats']['budget_frontiers']for x in logs),h=w['settled'][0]['hp'] if w.get('settled')else None)
def setup(path,slots,mask=6):
    global here,spec,cf
    here=path;spec=read(path/'start.json');faulthandler.enable();boot(path,slots,mask)
    cf=[0,0,0];hooks={}
    def pre(module,ins):hooks[id(module)]=time.perf_counter_ns()
    def post(module,ins,out):cf[1]+=time.perf_counter_ns()-hooks.pop(id(module))
    for lane in lab.live.nv.LAB.lanes.values():
        sc=lane.sc;old=sc.values
        sc.model.register_forward_pre_hook(pre);sc.model.register_forward_hook(post)
        def meter(*a,_old=old,**kw):
            start=time.perf_counter_ns();z=_old(*a,**kw);cf[0]+=time.perf_counter_ns()-start;cf[2]+=1
            return z
        sc.values=meter
    r=read(K/'pilot.gz')[0];pool,_=xp.roster('b2',128)
    b=loadfight(r,pool[r['world_key']])
    for name in ['N','P','RC']:arm(name,b,'cut')
def measure(name,b,mode,extra=0,micro=0):
    cf[:]=[0,0,0]
    a=arm(name,b,mode,extra,micro)
    return a,note(a)|dict(c_ns=list(cf))
def check(path,b,base,a):
    if not pair_eq(base,a):
        emit(here/'incident'/(path+'.gz'),[b,base,a])
        raise RuntimeError(('differential',path))
def work(job):
    m,x,rows=job;source=xp.getdata(x);out=[]
    for i,r in rows:
        ensure();b=bound(r,source,x);items=[];mode=spec['mode'];arms=spec['arms']
        if mode=='proof':
            base,z=measure('N',b,'cut')
            probe=2 if i<8 else 1
            a,y=measure('RC',b,'cut',8|16,probe)
            check(str(i),b,base,a)
            trace=head(a)['nplan']['micro']
            assert trace['checks']==z['native']
            out.append(dict(i=i,row=r,reference=base,shadow=a,stats=z,trace=trace))
            continue
        if mode=='fight':
            order=arms[i%len(arms):]+arms[:i%len(arms)]
            if (i//len(arms))%2:order=order[::-1]
            tickets={};meter={}
            for name in order:
                a,z=measure(name,b,mode)
                tickets[name]=a;meter[name]=z
            for name in set(arms)-{'N','P'}:check(str(i),b,tickets['N'],tickets[name])
            out.append(dict(i=i,row=r,meter=meter,tickets=tickets,order=order))
            continue
        base=None;keep={}
        for j in range(spec['rounds']):
            t=(i+j)%len(arms);order=arms[t:]+arms[:t]
            for armid in order+order[::-1]:
                a,z=measure(armid,b,'cut')
                if armid!='P':
                    if base is None:base=a
                    else:check(str(i),b,base,a)
                if armid in keep:check(str(i),b,keep[armid],a)
                keep[armid]=a
                items.append([j,armid,z])
        out.append(dict(i=i,row=r,samples=items,receipts=keep))
    return publish(here,job,out)
def run(tag,build,mode,n,workers,arms,role='pilot',rounds='3'):
    assert tag.isalnum() and role in ['hold','pilot']and mode in ['cut','fight','proof']
    n=int(n);workers=int(workers)
    root=K/tag
    if role=='hold':
        lock=read(K/'lock.json')
        assert n==lock['n'] and arms==lock['arms']and build==lock['build'] and mode=='fight'
    assert fh(K/(role+'.gz'))==read(K/'open.json')[{'hold':'hold','pilot':'pilots'}[role]]
    rows=read(K/(role+'.gz'))[:n]
    meta=read(K/'build'/build/'meta.json')
    spec0=dict(mode=mode,arms=arms.split(','),build=build,n=n,role=role,workers=workers,roster=sig(rows),rounds=int(rounds),
          inputs={p.name:fh(p)for p in [H25/'bench25.py',H25/'common25.py']},version=meta['binary'])
    if not root.exists():prep(root,meta['binary'],spec0)
    else:assert spec0=={k:v for k,v in read(root/'start.json').items() if k!='at'}
    launch(root,work,jobs_for(rows),workers,setup)
    print('bytes',elapsed_store(root))
if __name__=='__main__':run(*sys.argv[1:])
