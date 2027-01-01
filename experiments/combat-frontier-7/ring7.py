"""Matched process-resident clocks. Observe online work through receipt of a settlement.
P and T keep their historical whole clocks. The F7 clock also includes job assembly,
guard checks and result validation. No output compression or offline replay on any clock."""
import matches7 as matches
from hub7 import *
from f7_projector import launch,version
class Watch:
    def __init__(self,t):self.target=t
    def __getattr__(self,name):return getattr(self.target,name)
    def run(self,*args):
        mark=tick()
        z=self.target.run(*args)
        outer=tick()-mark
        z['inner7']=z['wall']
        z['outer7']=outer
        z['wall']=outer/1.e9
        assert 0<=z['inner7']<=z['wall']+1.e-8
        return z
def worker(*a):
    matches.version=version
    matches.launch=lambda t:Watch(launch(t))
    matches.worker(*a)
def ordering(n,names,rev):
    seq=[]
    for i in range(n):
        shift=i%len(names)
        order=names[shift:]+names[:shift]
        if (i//len(names))%2:order.reverse()
        seq.extend((i,v)for v in order)
    if rev:seq.reverse()
    return seq
def run(label,tag,group,order,rev='0'):
    assert label.isidentifier()
    cases=panel(group);names=order.split(',')
    assert {'P','T'}<=set(names)and len(names)==len(set(names))
    assert not (W/label).exists()and not(H/'matches'/label).exists()
    pulse('prepare'+label,True)
    direction=bool(int(rev));schedule=ordering(len(cases),names,direction)
    def receive(p):
        while True:
            s=p.stdout.readline()
            if not s:raise RuntimeError((p.pid,p.poll()))
            if s.startswith('#7#'):return json.loads(s[3:])
            print(s.strip()[:150],flush=True)
    def command(p,text):
        p.stdin.write(text+'\n');p.stdin.flush()
        return receive(p)
    start=tick();work={};seq=[];headers=[]
    with ExitStack()as ctx:
        for side in ('E','P','T'):
            child=ctx.enter_context(subprocess.Popen([sys.executable,'-B','-X','utf8',str(X/'ring7.py'),
                  'worker',label,tag,group,side,order],stdin=-1,stdout=-1,text=True,encoding='utf8',cwd=X))
            ctx.callback(child.stdin.close)
            work[side]=child
        for m,p in work.items():
            head=receive(p);headers.append(head)
            print('loaded',head,flush=True)
        pick=lambda x:work[x if x in ('P','T')else'E']
        warm=[command(pick(m),'-1 '+m)for m in names]
        ready=tick()
        for n,(i,m)in enumerate(schedule):
            if n%30==0:pulse('running'+label)
            offset=tick()-start
            value,duration=command(pick(m),str(i)+' '+m)
            assert value[:2]==[cases[i][0]['id'],m]
            seq.append([n,i,m,offset,duration,value])
            if (n+1)%(10*len(names))==0:print(label,n+1,'of',len(schedule),round((tick()-ready)*1e-9,1),flush=True)
        done=tick()
        for side,p in work.items():assert command(p,'exit')=='done'and p.wait()==0
    log(H/'matches'/label/'order.json',dict(group=group,binary=tag,reverse=direction,arms=names,
        total=tick()-start,ready=ready-start,online=done-ready,when=pulse('finish'+label),
        order=seq,warm=warm,headers=headers))
if __name__=='__main__':
    if sys.argv[1]=='worker':worker(*sys.argv[2:])
    else:run(*sys.argv[1:])
