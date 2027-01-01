"""Autonomous fixed-fight runs. Instantiates exactly one backend per process."""
from hub7 import *
import policy_f6
Alias=host6.Engine
def trusted():
    from os.path import normcase
    roots=[normcase(str(k)+os.sep) for k in (W6,W5)]
    deny=host5.Fence.hook
    def hook(self,ev,args):
        if ev=='open'and isinstance(args[0],str)and not(args[1]and any(k in args[1]for k in 'wxa')):
            name=normcase(os.path.abspath(args[0]))
            if any(name.startswith(prefix)for prefix in roots):self.fail('prior')
        return deny(self,ev,args)
    host5.Fence.hook=hook
def version(name):
    if name in ('C','R'):return {}
    if name=='N':return dict(mode=2)
    if name=='Z':return dict(mode=2,audit=True,detail=True)
    if name[0]=='W'and name[1:].isdigit():return dict(limit=int(name[1:]))
    import fast7
    return fast7.config(name)
def launch(binary):
    trusted()
    if binary in ('beta','cold1'):
        return Alias(binary)
    import engine7
    return engine7.Controller(binary)
def run1(e,r,b,mode,cfg,file,offline=None):
    start=tick()
    try:
        x=e.run(b,cfg,offline)
        w=x['world']
        sample=dict(case=r,b=b,result=x,mode=mode,cfg=e.opts,offline=offline)
        if file:log(file,sample)
        return [r['id'],mode,round(x['wall'],4),w['settled'][0]['hp'],len(w['search_log']),
             sum(l.get('f6',{}).get('pick',0)!=0 for l in w['search_log'])]
    except Exception as ex:
        if file:log(file.with_suffix('.incident'),dict(id=r['id'],mode=mode,exception=str(ex)[:560],ns=tick()-start))
        raise
def run(label,binary,group,modes,part=0,parts=1,stop=0,specific=None):
    if isinstance(modes,str):modes=modes.split(',')
    arms={n:version(n) for n in modes}
    a=int(part);s=int(parts)
    batch=[(r,b)for i,(r,b)in enumerate(panel(group)) if i%s==a and(not specific or r['id']in specific)]
    if int(stop):batch=batch[:int(stop)]
    assert batch
    token=label+str(a)
    pulse('begin'+token,True)
    with closing(launch(binary))as e:
        print('ready',binary,group,token,len(batch),round(e.load*1e-9,1),flush=True)
        for ii,(r,b) in enumerate(batch):
            if ii%20==0:pulse('batch'+token)
            out=[]
            for n in (modes if ii%2==0 else modes[::-1]):
                file=W/label/n/(r['id']+'.gz')
                assert not file.exists()
                out.append(run1(e,r,b,n,arms[n],file))
            print(ii,out,flush=True)
        log(H/'jobs'/(token+'.json'),dict(clock=pulse('end'+token),group=group,arms=arms,ids=[r['id']for r,_ in batch],identity=e.identity()))
if __name__=='__main__':run(*sys.argv[1:])
