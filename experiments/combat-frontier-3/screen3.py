from journey3 import *
from replay3 import check
pilots=['risk1','align1','common2','strong2']
opts=dict(cols=7,scenes=2,layers=3)
settings2={'f':opts,'u':dict(opts,common=True,erase=True),'v':dict(opts,erase=True),'c':dict(opts,common=True),
           'w':dict(opts,common=True,erase=True,cols=14)}
def screen(arms,n=47):
    start=time.monotonic();guard(True)
    folder=W/'screen';folder.mkdir(exist_ok=True)
    with fac.closing(Planner('align',folder/(arms+'.log')))as h:
        for j,r in enumerate(roster('dev')[:n]):
            for a in (arms if j%2==0 else arms[::-1]):
                cfg=settings2[a]
                p=folder/f'{a}-{j}.gz'
                if p.exists():continue
                s='align1'if a=='f'else 'common2'if a=='u'else ''
                if j<12 and s:
                    q=get(W/f'{s}/{j}.gz');assert q['cfg']==cfg;record(p,q);continue
                y=measure(h,dict(**port.req(r),options=cfg,save=True))
                record(p,dict(r=r,tag='align',cfg=cfg,result=y))
                if 'error'in y:print('failure',j,a,y['error'],flush=True);continue
                print(a,j,y['settled'],round(y['online']/1e6),round(time.monotonic()-start),flush=True)
def audit(arms):
    attach()
    with fac.closing(port.Host('confirm1',math=False))as h:
        for series in (pilots if arms=='pilot' else arms):
            for j,r in enumerate(roster('dev')[:12 if arms=='pilot'else 47]):
                f=f'{series}/{j}.gz'if arms=='pilot'else f'screen/{series}-{j}.gz'
                p=W/f;d=HOST/'proof'/f
                if d.exists():assert get(d)['input']==digest(p);continue
                q=get(p);assert q['r']==r
                if 'error' in q['result']:continue
                t=check(h,r,q['result'])
                record(d,dict(input=digest(p),result=t))
            print(series,'verified',flush=True)
if __name__=='__main__':
    if sys.argv[1]=='verify':audit(sys.argv[2])
    else:screen(sys.argv[1])
