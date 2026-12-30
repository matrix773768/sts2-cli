"""Secondary same-start benchmark for the unmodified deployment. Separate from the two-arm lock."""
from playrun import *
LOCK='9f2de2b7d2bd44ece2a13b7c38e2bef5a89d97d71176ddb077a23ad65fc2d5cf'
def setup():
    verify()
    assert locked()==LOCK
    sys.path.insert(1,str(ROOT/'engine'))
    from OuterRoute import session as ss
    work=OUT/f'l{os.getpid():x}{time.time_ns()%(1<<32):x}'
    work.mkdir()
    ss._start(get_config(),work)
    assert digest(ss.lab.bridge.exe)==ss.BINARY_HASH
    return ss
def actual(ss,case):
    guard();seed=case['seed'];before=time.perf_counter_ns()
    w,v=ss._actual(seed,False)
    end=time.perf_counter_ns()
    assert v['seed']==w['world']==seed and v['outer']=='P2'and v['combat']=='ALL96-26121911'
    assert (v['verified']and v['verification']=='FULL'and v['status']in ('Death','Boss2Clear'))or (
            v['verification']=='FULL-prefix'and v['status']=='ActionLimit')
    assert w['steps']==len(w['tape'])and len(w['ov_fights'])==len(w['settled'])+int(v['status']=='ActionLimit')
    assert v['prefix_verified']and v['proof']['actual'] and v['proof']['outside']
    return dict(elapsed_ns=end-before,valid=v['verified'],status=v['status'],proof=v['proof'],signature=v['signature'],
        world={k:w[k] for k in ('steps','world','status','tape','settled','ov_fights','ov_end','hash','act2_milestones')})
def pin():
    ss=setup();checks=[]
    try:
        for i in range(2):
            case=old.get('registry.json')['worlds']['dev'][i]
            a=actual(ss,case);f=old.OUT/f'p2/dev/{i:04}.gz'
            assert a['valid']and a['world']==read(f)['world']
            checks.append(dict(i=i,dev=digest(f),end=a['signature'],steps=a['world']['steps']))
    finally:ss.lab.close()
    record=dict(main=LOCK,at=now(),checks=checks,n=512,code=digest(HOME/'official.py'),
        registry=digest(OUT/'registry.json'),config=digest(ROOT/'configs/rep-outer-official.json'),
        role='Separate descriptive comparisons P minus ALL96 and T minus ALL96, all 512 main starts. Same endpoints, paired bootstrap and exact test. No policy or primary change.')
    info('L',save('separate/lock.json',record))
def worker(j,n):
    lock=get('separate/lock.json')
    assert lock['code']==digest(HOME/'official.py') and lock['registry']==digest(OUT/'registry.json')
    assert lock['main']==LOCK
    token=digest(OUT/'separate/lock.json')
    roles=get('registry.json')['worlds']['paired']
    ss=setup()
    try:
        for i in range(j,lock['n'],n):
            item=roles[i];loc=slot('separate','L',i)
            if (OUT/loc).exists():
                assert get(loc)['token']==token
                continue
            base=dict(arm='L',token=token,i=i,donor=sha(item['master'].encode())[:16])
            save(f'issued/separate/L/{i:04}.json',dict(**base,at=now()))
            x=actual(ss,item)
            save(loc,orjson.dumps(dict(**base,result=x),option=orjson.OPT_NON_STR_KEYS))
            if (i//n)%25==0:info('L',i)
    finally:ss.lab.close()
def start(n):
    assert 1<=n<=6
    processes=[]
    for j in range(n):
        if j:time.sleep(1.75)
        processes.append(subprocess.Popen([sys.executable,'-B','-u','-X','utf8',__file__,'worker',str(j),str(n)]))
    codes=[p.wait()for p in processes]
    assert codes==[0]*n,codes
if __name__=='__main__':
    task,*args=sys.argv[1:]
    dict(pin=pin,worker=worker,start=start)[task](*map(int,args))
