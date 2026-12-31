from screen3 import *
variants=dict(b=dict(opts,bridge=True),k=dict(opts,bridge=True,wave=True),r=dict(opts,wave=True),w=dict(opts,cols=21))
def run(arms,n):
    folder=W/'screen';guard(True)
    with fac.closing(Planner('bridge',folder/('c3'+arms+'.log')))as h:
        for j,r in enumerate(roster('dev')[:n]):
            for a in (arms if j%2==0 else arms[::-1]):
                cfg=variants[a];p=folder/f'{a}-{j}.gz'
                if p.exists():continue
                y=measure(h,dict(**port.req(r),options=cfg,save=True))
                record(p,dict(r=r,tag='bridge',cfg=cfg,result=y))
                print(a,j,y.get('settled'),round(y.get('online',0)/1e6),flush=True)
if __name__=='__main__':run(sys.argv[1],int(sys.argv[2]))
