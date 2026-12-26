"""Expectation planner API and separate public adapter. No master, tape or HP stratification key is passed to Roll."""
from opt import *
class Roll:
    def __init__(self,tag):
        self.tag=tag
        exe=J/'build'/tag/'roll.exe'
        assert hashfile(exe)==read(exe.with_name('meta.json'))['binary']
        self.p=subprocess.Popen([exe],stdin=-1,stdout=-1)
    def ask(self,data):
        self.p.stdin.write(data+b'\n');self.p.stdin.flush()
        x=self.p.stdout.readline();assert x
        return x.strip()
    def clear(self):
        assert self.ask(b'clear')==b'ok'
    def close(self):
        self.p.stdin.close();assert self.p.wait()==0
    def quote(self,state,a,t,model,work,reset=False):
        g,h,b,e,d=state
        data=(work,int(reset),a,t,*g,*b,*h,e,d,model)
        p,v,*z=self.ask(' '.join(map(str,data)).encode()).split()
        return dict(path=word(p),t=t,v=float(v),work=work,**dict(zip(('visits','edges','hits','states','menus','ns'),map(int,z),strict=True)))
def config(depth=4,model=2,roll=True,work=500000,**extras):
    return dict(depth=depth,model=model,roll=roll,work=work,**extras)
def opening(i,a,f):
    root=origin(i,a,f);g,h,b=see(a,f,[root],deck(a))
    return g,h,b,3,0
def follow(a,f,targets):
    e,d=targets[0][4:6]
    if targets[0][0]:
        g,h,b=see(a,f,[y[1]for y in targets],targets[0][2])
        k=next(j for j,y in enumerate(targets)if y[1]==g)
    else:
        h=counts(f['board']['hand']);b=counts(f['board']['bag'],True)
        [k]=[j for j,y in enumerate(targets)if y[2:4]==(b,h)]
        g=targets[k][1]
    return (g,h,b,e,d),k
def choose(planner,st,a,conf,old,first,remaining):
    # Previous policy is regenerated from the same completed depth, with no
    # speculative continuation until after the new observation is received.
    model=conf['model'];rates=[];suggest=None;choice=None
    if old>0:
        suggest=planner.quote(st,a,old,model,100000)
        assert suggest['path'];choice=suggest
    target=conf['depth']+int(conf.get('after_draw',False) and st[3]<3)
    if remaining>0 and (not old or conf['roll']and old<target and old<=conf.get('maxold',target)):
        s=planner.quote(st,a,target,model,min(remaining,conf['work']),first)
        rates.append(s)
        if s['path']:choice=s
        if not choice and target>=4 and conf['work']>=10000:
            for t in range(target-1,2,-1):
                s=planner.quote(st,a,t,model,min(conf['work'],300000));rates.append(s)
                if s['path']:
                    choice=s;break
        if not choice and target>2 and conf['work']>=2000:
            s=planner.quote(st,a,2,model,2000);rates.append(s)
            if s['path']:choice=s
    if not choice and not first:
        s=planner.quote(st,a,1,model,5000);rates.append(s)
        assert s['path'];choice=s
    status='new'if not suggest else 'keep'if not rates or not rates[-1]['path']else 'same'if suggest['path']==choice['path']else 'change'
    return choice,dict(previous=suggest,tries=rates,status=status)
def fight(lab,planner,n,i,a,conf):
    # The controller owns the native environment. The solver process reads only
    # abstract count vectors, publicly observed phase, remaining horizon and work.
    f=lab.start(n);frames=[f];moves=[];parts=[];cost=0;old=0;fb=False
    start=time.perf_counter_ns()
    st=opening(i,a,f)
    while 'board'in f:
        assert len(moves)<180
        assert matches(a,st[0],f['board']) and f['board']['energy']==st[3] and f['board']['block']==st[4]
        cap=conf.get('total',1000000000)
        if time.perf_counter_ns()-start>conf.get('timeout_ns',60_000_000_000):cap=0
        r,part=choose(planner,st,a,conf,old,not parts,cap-cost)
        cost+=sum(x['visits']for x in part['tries'])+(part['previous']or{}).get('visits',0)
        part.update(root=st,at=len(moves),t=r['t']if r else 0)
        parts.append(part)
        if not r:
            assert not moves
            fb=True
            w,bill=host.play(n,'P')
            assert w['audit_root_public']['board']==f['board']
            moves=w['tape'];frames.extend(lab(actions=moves));part.update(bill=bill)
            first=time.perf_counter_ns()-start
            break
        path=r['path']
        paid,targets,den,size=boundary(a,*st,path)
        assert len(path)==size
        part.update(path=path,paid=paid,den=den,value=r['v'])
        if not moves:first=time.perf_counter_ns()-start
        for k in path:
            idx=f['menu'].index(k);moves.append(idx);f,=lab(actions=[idx]);frames.append(f)
        if 'board'not in f:break
        st,branch=follow(a,f,targets);old=r['t']-targets[branch][0]
        part.update(branch=branch,weight=targets[branch][-1])
    planner.clear()
    assert 'board'not in frames[-1]
    return frames,moves,dict(fallback=fb,parts=parts,work=cost,first=first,elapsed=time.perf_counter_ns()-start)
def short(lab,pl,n,i,a,cfg):
    st=tick(pl.p)
    frames,tape,log=fight(lab,pl,n,i,a,cfg)
    duration=elapsed(st,pl.p)
    cnt=Counter();r,l,H=replay(n,frames,cnt)
    assert len(tape)==cnt['step']
    return dict(n=n,i=i,a=a,config=cfg,root=rid(r),loss=l,digest=sha(raw(frames)),c=cnt,tape=tape,**log,**duration)
if __name__=='__main__':
    tag=sys.argv[1];lab=Lab();pl=Roll(tag)
    cases=read(J/'controls/plan.json')['cases']
    for s,i,a in cases:
        for depth in (3,4,5):
            f=J/f'proto/{tag}/{i}-{a}-{depth}.gz'
            if f.exists():continue
            x=short(lab,pl,seed(s,i,a),i,a,config(depth))
            store(f,x)
            print(i,a,depth,round(x['wall']/1e6),x['loss'],x['work'],[p['t'] for p in x['parts']],flush=True)
    lab.close();pl.close()
    print(now())
