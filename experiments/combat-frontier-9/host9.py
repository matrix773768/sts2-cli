"""Retarget the frozen F8 host. Only the test harness reads historical boards."""
from f9 import *
import native8 as n,join8 as j
from native8 import f7,h,ad
import public7,truth7,public8 as pub
from contextlib import ExitStack
# Every writable destination, including child host logs, belongs to this run.
for mod in (n,j,h,h.old,h.host5,h.host6,h.clk):
    mod.H=mod.HOST=H;mod.W=W;mod.D=D
old_hook=h.host5.Fence.hook
blocked=tuple(os.path.normcase(str(p)+os.sep)for p in (U,G))
def block(self,event,args):
    if event=='open' and isinstance(args[0],str)and os.path.normcase(os.path.abspath(args[0])).startswith(blocked):
        self.fail('history8')
    return old_hook(self,event,args)
h.host5.Fence.hook=block
n.guard=j.guard=h.guard=guard
def subset(name):
    d=get(D/'BASE.json')['plan']
    if name=='held':return get(G/'confirm.gz')
    src=[(r,b)for r,b in board('hard')if r['donor'] in d['fixed' if name=='reserve'else 'lab']]
    return [next(q for q in src if q[0]['cell']==c)for c in CELLS]if name=='pilot'else src
def attach(ctx,exe):
    j.SERVICE=ctx.enter_context(closing(pub.Pipe(exe)))
    e=ctx.enter_context(closing(n.start()))
    public7.dispatch=j.route
    return e
def proof(name,exe):
    verify('BASE');data=subset('pilot')
    hist={(m,r['id']):get(U/'pre'/m/(r['id']+'.gz'))for r,b in data for m in ('Joint','Plan')}
    t=tick(name,True);out=[]
    with ExitStack()as ctx:
        e=attach(ctx,exe)
        for r,b in data:
            for m in ('Joint','Plan'):
                j.SERVICE.memo.clear()
                x=e.run(b,j.cfg(m))
                rec=dict(case=r,b=b,mode=m,cfg=e.opts,result=x,offline=None)
                ref=hist[m,r['id']]
                assert truth7.semantic(rec)==truth7.semantic(ref),r['id']
                runs=lambda q:[a['join8']for l in q['result']['world']['search_log']if (a:=l['f6'].get('result7',{})).get('join8')]
                assert runs(rec)==runs(ref)and (m!='Joint'or runs(rec))
                h.log(W/name/m/(r['id']+'.gz'),rec)
                out.append(dict(id=r['id'],cell=r['cell'],arm=m,settled=x['world']['settled'][0]['hp'],quotes=len(runs(rec)),s=x['wall'],digest=h.sig(truth7.semantic(rec))))
                print(out[-1],flush=True)
        assert not e.identity()['denied']
        log(H/(name+'.json'),dict(start=t,finish=guard(),identity=e.identity()))
    table(name,out)
if __name__=='__main__':proof(sys.argv[1],U/'bin/proto.exe' if len(sys.argv)==2 else W/'bin'/sys.argv[2])
