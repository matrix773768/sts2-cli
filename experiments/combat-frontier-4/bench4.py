from habitat4 import *
import journey3 as oldrun
from replay3 import check
measure=bind(oldrun.measure,guard=guard)
class Client(oldrun.Planner):
    __init__=bind(oldrun.Planner.__init__,HOST=HOST)
def request(r,cfg):return dict(**port.req(r),options=cfg,save=True)
def run(group,tag,configs,ids,history=False,verify=False):
    pop=regression()if history else dev()
    folder=W/group;guard(True)
    t=time.monotonic()
    with closing(Client(tag,folder/f'worker-{time.time_ns()}.log'))as h:
        for j in ids:
            r=pop[j]
            for m in list(configs)[::1-2*(j%2)]:
                p=folder/f'{m}-{j}.gz';cfg=configs[m]
                if p.exists():assert get(p)['cfg']==cfg;continue
                y=measure(h,dict(**request(r,cfg),check=verify))
                record(p,dict(r=r,result=y,cfg=cfg,tag=tag,when=now(),m=m,j=j))
                if 'error'in y:print('fail',j,m,y['error'],flush=True);continue
                orig=get(old.W/(f'trial/0-{j}-F.gz'if history else f'screen/k-{j}.gz'))['result']
                equal=y['tape']==orig['tape'] and all(q['rank']==t['rank']for q,t in zip(y['log'],orig['log']))
                print(m,j,y['settled'],orig['settled'],int(equal),round(y['request']/1e6),round(time.monotonic()-t,1),flush=True)
def audit(group):
    attach()
    with closing(port.Host('confirm1',math=False))as h:
        for p in (W/group).glob('*.gz'):
            dst=HOST/f'proof/{group}/{p.name}'
            if dst.exists():assert get(dst)['input']==digest(p);continue
            d=get(p);y=d['result']
            if 'error'in y:continue
            out=check(h,d['r'],y)
            record(dst,dict(input=digest(p),result=out))
            print(p.name,out['settled'],out['paid'],flush=True)
if __name__=='__main__':
    if sys.argv[1]=='initial':
        run('initial','public',dict(F0=K),range(12))
        run('former','public',dict(F0=K),[15,52,38,7,54,13,22,29,62],True)
    elif sys.argv[1]=='audit':
        for label in sys.argv[2:]:audit(label)
