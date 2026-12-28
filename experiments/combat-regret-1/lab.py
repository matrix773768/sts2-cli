"""Access to the frozen mathematical domain. Only this run may receive writes."""
from pathlib import Path
import os,sys
SEVEN=Path(__file__).resolve().parent.parent/'combat-tree-7'
sys.path.insert(1,str(SEVEN))
import site7 as seven
from site7 import *
from adapt7 import schedule
from scan7 import trace4
from tools7 import DRINK,DROP
HOME=Path(__file__).resolve().parent
R7=seven.OUT
OUT=LOG/'combat-regret-1'/os.environ.get('REGRET_RUN','run01')
assert OUT.resolve().parent==LOG/'combat-regret-1' and __debug__ and R7.name=='run01'
DOC=ROOT/'docs/combat-regret-1'if OUT.name=='run01'else OUT/'tables'
env5.OUT=OUT;env5.DOC=DOC
BASE='a04bfa8f3995cdd43107f0d637cb1bff48ad86a1'
START='2026-12-28T20:58:42+08:00'
STAMP7='6c6f8cda4e25fc73ffe1bf5a85d749d9dcb3de9ef826805bd849fdbe9b5a3fd8'
def hist(n):return get(R7/n)
def pins():
    seven.pins()
    assert digest(R7/'closed.json')==STAMP7
    c=hist('closed.json')
    for n,(sz,h)in c['code'].items():assert digest(SEVEN/n)==h
    assert digest(R7/'build/g/serve.rs')==hist('lock.json')['engine']['source']
    assert digest(R7/'lock.json')==c['receipt']['lock']
    assert digest(R6/'pool.gz')==hist('start.json')['cohort']
    assert digest(G1)==G1HASH
def rows(g):
    if g=='dev':return group('pilot')
    return past('pool.gz')
def key_of(g,i,k,r):
    if g=='dev':return seven.makekeys(r,k,'pilot')
    if g=='hist':return seven.makekeys(r,k,'locked')
    assert g=='panel'
    return number('regret1','frozen-E58',r['entry'],k)
def launch():
    guard();pins()
    assert sh('rev-parse','HEAD')==BASE and sh('branch','--show-current')==BRANCH
    a=rows('dev');b=rows('panel')
    assert len(a)==24 and len(b)==128 and len({r['master']for r in a+b})==152
    assert all(r['room']=='Normal'and not r['state'][124]and r['split']==1 for r in b)
    banned={v[2]for v in hist('lock.json')['grid']+past('lock.json')['grid']+hist('cap/plan.json')['keys']+hist('debit/plan.json')['keys']+prev('lock.json')['roster']['test']}
    candidates=[[i,k,key_of('panel',i,k,r),r['entry'],r['master']]for k in range(8)for i,r in enumerate(b)]
    assert len({v[2]for v in candidates}-banned)==1024
    plan=dict(start=START,at=now(),free=watch(),base=BASE,branch=BRANCH,t7=STAMP7,math=digest(LIB),teacher=digest(G1),
        trace=digest(V35/'full.exe'),v1=digest(LOADER/'serve.exe'),pool=digest(R6/'pool.gz'),dev=hist('start.json')['pilot'],
        scope='NoSL Normal A10 settled mathematical domain, cumulative positive payments. No model fitting, promotion, push or split 2.',
        dev_plan='24 historical pilot worlds, first two keys, every E58 decision. Historical keys separately available for descriptive work.',
        design='all 128 historical DEV masters, fresh keys in order. Use whole blocks and all public decision points. Freeze scaling after pilot.',
        grid=candidates)
    print(save('start.json',plan),watch())
def read(g,j):
    x=get(f'inputs/{g}/{j}.gz')
    return x,old.roots(x['v'])
def collect(g,k0,k1,nw):
    pins();pop=rows(g);n=len(pop);plan=get('start.json');at=elapsed()
    def work(w,items):
        with old.serve('v1',MODELS)as p,old.serve('v35p')as tr:
            for j in items:
                dest=OUT/f'inputs/{g}/{j}.gz'
                if dest.exists():continue
                k,i=divmod(j,n);r=pop[i];key=key_of(g,i,k,r)
                if g=='panel':assert plan['grid'][j]==[i,k,key,r['entry'],r['master']]
                v=old.play(p,r,key,flags=1)
                assert old.check(v);ss=trace4(tr,r,key,v);rr=old.roots(v)
                assert len(ss)==len(v['T'])and all(t[1:4]==[u['path'],u['l'],u['c']]for u,t in zip(rr,v['T']))
                if g in ('dev','hist'):
                    other=hist(f'scan/{i}-{k}.gz')['games']['58']if g=='dev'else hist(f'transfer/{j}.gz')['games']['E-B']
                    assert old.tape(v)==old.tape(other) and v['B'][0][:3]==other['B'][0][:3]
                save(dest,dict(j=j,i=i,k=k,key=key,entry=r['entry'],v=v))
                if j%256==0:print(g,j,round(elapsed()-at,2),watch())
    batch=list(range(int(k0)*n,int(k1)*n));schedule(batch,int(nw),work)
    cnt=Counter()
    for j in batch:
        x,q=read(g,j);cnt.update(games=1,decisions=len(q),candidates=sum(t['n']for t in q),paid=x['v']['B'][0][0],single=sum(t['n']==1 for t in q))
        for t in q:cnt['disagree']+=t['a'][t['idx']][8]>min(y[8]for y in t['a'])+1
    print(cnt,elapsed()-at)
    save(f'inputs/{g}-{k0}-{k1}.json',cnt)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
