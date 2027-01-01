"""Resume only missing development cells. Never overwrite completed results.
Whole-fight timing here is for rough capacity planning under concurrent use."""
from hub7 import *
import pairs7,play7
ARMS=[f'B_{m}_10_{i}'for i in range(5)for m in ('shrink','fixed','paired','switch','D2','vote')]
def incident():
    a=list((W/'extraOracle').glob('*.gz'))
    b=list((W/'treatment').glob('*/*.gz'))
    assert len(a)==164 and len(b)==809
    log(H/'memory.json',dict(at=pulse('memory',True),before=guard(),unit='bytes',
        incidents=[dict(name='extraOracle',session=83368,ram=3496501248,free=96314212352,saved=len(a)),
            dict(name='treatment',session=69074,ram=3492691968,free=96288522240,saved=len(b))],
        reason='hub5.guard() required >3500000000 free physical. No attempt to weaken. Reduce simultaneous workers.',
        partial={p.relative_to(W).as_posix():digest(p)for p in a+b}))
def settle():
    name='extraOracle'
    pool=pairs7.load('extraPairs')
    good=[];todo=[]
    for o,r,b in pool:
        i=o['index'];p=W/name/f'{i:04}.gz'
        if not p.is_file():todo.append((o,r,b));continue
        u=get(p)
        assert u['o']==o and u['cfg']==[{},13]and u['mode']=='C'and len(u['samples'])==80 and u['offset']==0
        good.append(i)
    print('reuse',len(good),'missing',len(todo),flush=True)
    assert len(pool)==249
    if todo:
        pairs7.load=lambda _:todo
        pairs7.batch(name,'cold1','extraPairs','C',13,80)
def cells():
    saved=[];pending=[]
    cfg={k:play7.version(k)for k in ARMS}
    for i,(r,b)in enumerate(panel('hard')):
        for m in (ARMS if i%2==0 else ARMS[::-1]):
            p=W/'treatment'/m/(r['id']+'.gz')
            if not p.is_file():
                pending.append((i,r,b,m,p));continue
            assert get(p)['case']==r
            saved.append([r['id'],m])
    print('reuse',len(saved),'missing',len(pending),flush=True)
    assert len(saved)+len(pending)==6780
    pulse('resumetreatment',True)
    with closing(play7.launch('replan1'))as e:
        for i,r,b,m,p in pending:
            play7.run1(e,r,b,m,cfg[m],p)
            if m in (ARMS[0],ARMS[-1]):
                pulse('cell7')
                if i%10==0:print('entry',i,m,flush=True)
        log(H/'jobs/treatment0.json',dict(clock=pulse('endtreatment'),arms=cfg,saved=saved,group='hard',
            ids=list(dict.fromkeys(q[0]for q in saved+[[r['id'],m]for i,r,b,m,p in pending])),identity=e.identity()))
def other():
    from develop7 import compact
    compact('treatment','hard',','.join(ARMS))
def check():
    import time
    assert state()['left']>6000
    for _ in range(240):
        if guard(True)['ram']>10000000000:return
        time.sleep(15)
    raise TimeoutError('RAM pressure')
if __name__=='__main__':
    for s in sys.argv[1:]:
        dict(incident=incident,oracle=settle,check=check,arms=cells,compact=other)[s]()
