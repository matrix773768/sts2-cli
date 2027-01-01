from adapt11 import *
from net11 import Quotes,load,torch
torch.set_num_threads(1)
def model(k,seed=110,tag='main'):
    return get(H/'models'/f'{tag}_{k}_{seed}.json')
def preload(arms,tag='main'):
    for k in arms:
        rec=model(k,tag=tag)
        engines[k]=Quotes(load(rec))
def demo():
    q=cases('pilot')
    preload(['KB'],'boundedHier')
    with closing(connect())as host:
        for r,b in q[::2]:
            for m in ['KB','PNew','All']:
                y=run(host,b,m,save=True)
                print(r['id'],m,round(y['wall'],3),y['world']['settled'][0]['hp'],y['models11'],flush=True)
                store(W/f"demo2/{m}/{r['id']}.gz",dict(case=r,b=b,mode=m,cfg=host.opts,result=y))
if __name__=='__main__':demo()

