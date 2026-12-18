"""Extend a real Boss2Clear prefix with the O96 STOCK identity, never SF8."""
from night import *
from fastlane import ENV
from library import Writer,split,digest
from rp_trace import Trace,same
from multiprocessing.util import Finalize
from concurrent.futures import ProcessPoolExecutor
import rp_lab,rp_labs
V='unmodified-stage2'
R=X.parents[1]/'outer-replay-2/main/stage2/backend.json'
def register():
    assert sha(R)=='56add11dccb5c1a4c929a741a2aa93aad83e7097478d549686d43e9c21bd973e'
    p=JOB/V/'backend.json'
    for k in ('collector','proof3'):open_pin(read(R)[k])
    assert read(X/'design/os1.json')['engine']==rp_lab.BACKEND
    assert rp_lab.JOB==JOB
    if not p.exists():atomic(p,R.read_bytes())
    assert sha(R)==sha(p)
def setup():
    global LAB,TR
    os.environ.update(ENV)
    root=X/'runtime'/f'full-{os.getpid()}-{time.time_ns()}'
    LAB=rp_labs.Lab2(root,rp_labs.STOCK,False,V)
    Finalize(None,LAB.close,exitpriority=25)
    TR=Trace();Finalize(None,TR.close,exitpriority=30)
def play(s,t):
    gate(2200000000)
    d=LAB.play(s,prefix=t)
    assert d['verified'] and d['identity']=='O96' and not d['finish_guard'] and not d['result']['invalid']
    assert d['result']['arm']=='B2-NBC' and d['prefix']==len(t)
    w=d['world'];assert w['tape'][:len(t)]==t
    assert d['proof']['boundary']['milestones']['boss2']['step']==len(t)
    if d['status'] not in ('Death','Victory'):return d,None
    assert 'search' in d and d['proof']['actual']
    x=TR.run(s,w['tape']);same(w,x)
    assert x['death']==(d['status']=='Death') and x['victory']==(d['status']=='Victory')
    return d,x
def probe(s):
    old=obj(X/'engineering'/f'{s}.json.gz')['data']
    assert old['verified'] and old['status']=='Boss2Clear'
    t=old['world']['tape']
    d,x=play(s,t)
    print(d['status'],len(t),d['proof']['counts'],flush=True)
    wr=Writer()
    for f in x['fights']:
        if f['permanent']['act']==3:wr.add(s,'Legacy-A3','pilot',f,0)
    print(wr.counts,flush=True)
    return put(X/'engineering/third'/f'{s}.json.gz',d)
if __name__=='__main__':
    register()
    with ProcessPoolExecutor(1,initializer=setup) as pool:print(pool.submit(probe,int(sys.argv[1])).result())
