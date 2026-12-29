"""Paired dose pilots on DEV only. All changes act online on the entire fight."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from host10 import *
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
def config(name):
    return {
      'pilot':default(),
      'confirm':dict(cap=192,scope='original',look=setting(samples=44,pilot=10,width=6,extra=4,z=.20,margin=.60,extra_cost=.8,prior=.45,win=46.,screen_cost=.6)),
      'deep':dict(cap=192,scope='original',look=setting(samples=64,pilot=16,width=7,extra=5,z=.22,margin=.8,extra_cost=1.,prior=.55,win=68.,screen_cost=.7)),
      'strong':dict(cap=192,look=setting(samples=24,pilot=7,width=6,extra=4,z=.28,margin=.8,extra_cost=1.25,prior=.45,win=46.)),
      'domain':dict(cap=192,scope='original',look=setting(samples=24,pilot=7,width=6,extra=4,z=.28,margin=.8,extra_cost=1.25,prior=.45,win=46.)),
      'safe':dict(cap=192,look=setting(samples=28,pilot=7,width=5,extra=4,z=.65,margin=1.6,extra_cost=2.,prior=.65,win=42.)),
      'wide':dict(cap=384,look=setting(samples=24,pilot=7,width=6,extra=4,z=.35,margin=1.,extra_cost=1.5,prior=.6,win=40.))
    }[name]
def shard(tag,name,lo,hi,ix,total,cells):
    verify()
    dev=cohort('dev',192)
    settings=config(name)
    with closing(Host(tag))as v:
        n=0;delta=0;won=0
        for j in range(lo+ix,hi,total):
            for cell in cells:
                if j>=len(dev[cell]):continue
                guard()
                key=f'dev/{name}/{cell}-{j}.gz'
                if (OUT/key).exists():
                    d=get(key)
                    assert d['cfg']==settings and tag==d['tag']
                    continue
                r=p.development(v,dev[cell][j])
                x=v.play(r,settings)
                s=f'scout/{cell}-{j}.gz'
                rec=dict(result=x,cfg=settings,tag=tag,public=r['public'])
                if (OUT/s).exists():
                    sc=get(s);assert sc['public']==r['public']
                    rec['diff']=x['settled']-sc['settled']
                    delta+=rec['diff'];won+=int(x['won'])-int(sc['won'])
                save(key,orjson.dumps(rec));n+=1
                if n%40==1:info('pilot',name,ix,n,delta,won,guard()['ram'])
    return n
def run(tag,name,lo,hi,m,cells):
    assert 1<=m<=6 and 0<=lo<hi<=192 and all(c in CELLS for c in cells)
    with ProcessPoolExecutor(max_workers=m,mp_context=get_context('spawn')) as pool:
        jobs=[pool.submit(shard,tag,name,lo,hi,i,m,cells)for i in range(m)]
        info('reached',name,sum(x.result()for x in jobs))
if __name__=='__main__':run(*sys.argv[1:3],*map(int,sys.argv[3:6]),sys.argv[6:])
