from measure import *
from assemble import source
CFG.update(T25=(4,4,25,1),T75=(4,4,75,1))
def lock():
    assert not (Zs/'new.gz').exists() and git('rev-parse','HEAD')==BASEs
    assert (Zs/'build/curve/code.rs').read_bytes()==source().encode()
    arms=['full','J','T1','J3','H','H8']
    h={}
    for r in read(Zs/'dev.gz'):
        for a in arms:
            p=Zs/'curve'/(r['name']+'-'+a+'.gz')
            h[p.name]=hashfile(p)
    v=dict(when=now(),open=hashfile(Zs/'open.json'),dev=h,algorithm='T1',cfg=CFG,
        version=hashfile(Zs/'build/curve/roll.exe'),src=srcs(),
        rules='No parameter changes. All 12 held public states: full/J/T1/H8, shared quadrature offsets 25/50/75. Historical and held report separately. First 8 reserved physical continuations J v T1. FULL, no replacements, include first search and warm replanning.')
    print(puts('lock.json',v));puts(Ds/'LOCK.json',v)
def locked():
    z=read(Zs/'lock.json')
    assert hashfile(Zs/'lock.json')==hashfile(Ds/'LOCK.json') and z['open']==hashfile(Zs/'open.json')
    assert hashfile(Zs/'build/curve/roll.exe')==z['version']and z['cfg']=={k:list(x)for k,x in CFG.items()}
    for k,h in z['src'].items():assert hashfile(Hs/k)==h,k
    return z
def reveal():
    locked()
    p=Probe('g3');u=Unit('w')
    try:
        pts=[prepare4.prefix(p,u,r)for r in read(Zs/'open.json')['held']]
    finally:p.close();u.close()
    print(puts('new.gz',pts))
    for r in pts:print(r['name'],r.get('hp'),r.get('st',[None])[0])
def panel(f):
    return [r['name']for r in read(Zs/(f+'.gz'))if 'st'in r]
def check():
    locked();run('curve','curve',['full','J','T1','H8'],panel('new'))
def shift():
    locked();run('curve','curve',['J25','T25','T75','J75'],panel('dev')+panel('new'))
def repeat():
    # Equal time blocks per short observation and counterbalanced arm order.
    locked();data=inputs();u=Engines('curve')
    try:
        for i,r in enumerate(data.values()):
            n=r['name'];path=f'pairedtime/{n}.gz'
            if (Zs/path).exists():continue
            gate();obs=[]
            for rep in range(2):
                for arm in (['J','T1']if (rep+i)%2==0 else ['T1','J']):
                    cfg=CFG[arm]
                    ref=read(Zs/f'curve/{n}-{arm}.gz')['cold']
                    count=min(512,max(1,round(65000000/max(1,ref['ns']))))
                    a=clock2(u);ns=[]
                    for j in range(count):
                        q=ask(u,r['st'],r['mask'],cfg,0);ns.append(q['ns'])
                        assert q['path']==ref['path']and q['estimate']==ref['estimate']
                    tm=cost2(a,clock2(u));u.clear()
                    obs.append(dict(rep=rep,arm=arm,ns=ns,time=tm))
            puts(path,obs)
    finally:u.close()
if __name__=='__main__':{'lock':lock,'reveal':reveal,'check':check,'shift':shift,'repeat':repeat}[sys.argv[1]]()
