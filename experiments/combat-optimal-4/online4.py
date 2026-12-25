"""Cold combat cache. No offline depth, policy or result access."""
from fight4 import *
from stream4 import ctag,cap,avail
from duet4 import groups,interval
eps=dict(E1=F(1),E2=F(1,2),E3=F(1,10),E4=F(1,100),state=F(0))
def inspect_menu(a,g,h,e,d,out):
    l,u,m,path,p,stats,menu,bits=out
    assert set(menu)==set(segments(a,g,h,e,d))
    moves=groups(menu);assert set(moves)==set(legal(a,g,h,e))
    by={k:interval(v)for k,v in moves.items()}
    L,U=map(min,zip(*by.values()))
    assert [str(L),str(U)]==[l,u]
    if u=='inf':ch=None;aa=math.inf
    else:
        ch=path[0];assert by[ch][1]==U
        aa=max(F(0),U-min((v[0]for k,v in by.items()if k!=ch),default=U))
    return dict(L=l,U=u,mass=m,epsV=str(U-L),epsA=str(aa),action=ch,forced=len(by)==1,moves=moves,path=path,pay=p,bits=bits,exp=stats)
def hit(level,row):
    if row['U']=='inf':return False
    if level=='action':return row['epsA']=='0'and not row['forced']
    if level in eps:return F(row['epsV'])<=eps[level]
    return row['t']>=int(level[1:])
def fallback(n):
    w,cost=host.play(n,'P')
    return dict(tape=w['tape'],fallback=True,fb_ns=round(cost['wall']*1e9),fb_cpu=cost['cpu'],parts=[])
def run(lab,i,a,s,level,procs):
    n=seed(s,i,a);st=tick();t0=meter(lab.p)[0]
    data=dict(n=n,i=i,a=a,s=s,level=level)
    if level in ['P','W']:
        w,cost=host.play(n,level);v=lab(seed=n,init=True,actions=w['tape'])
        c=Counter();g,l,hist=replay(n,v,c)
        return dict(data,wall=round(cost['wall']*1e9),cpu=cost['cpu'],loss=l,win=c['win'],tape=w['tape'],digest=sha(raw(v)))
    f=lab.start(n);init=sha(raw(f));g,h,b=see(a,f,[origin(i,a,f)],deck(a))
    setup=tick()[0]-st[0];curve=[];proc=None;limit='depth';path=()
    horizons=list(range(1,13))+list(range(14,33,2))
    for t in horizons:
        if not cap(a,t):limit='width';break
        mode=1
        tag=ctag(a,t)if i in (7,19)else 'k'+str(width(a,t))
        if tag not in procs:procs[tag]=DP(tag)
        z=procs[tag]
        if proc is z and tag.startswith('c'):mode=0
        proc=z
        stamp=tick(z.p)
        q=z.call(mode,a,t,g,b,h,3,0,True)
        row=inspect_menu(a,g,h,3,0,q)
        y=elapsed(stamp,z.p)
        row.update(y,t=t,tag=tag,mode=mode,cumulative=tick()[0]-st[0],cpu_total=sum(x['cpu']for x in curve)+y['cpu'])
        curve.append(row)
        if hit(level,row):limit='met';path=q[3];break
        if level.startswith('B')and t>=int(level[1:]):limit='budget';break
        if y['peak']>=3e9:limit='memory';break
    data.update(curve=curve,limit=limit,setup=setup,init=init,root=[g,h,b,3,0])
    if not path:data.update(fallback(n))
    else:
        parts=[];tape=[];v=[f];e=3;d=0;left=t
        while True:
            stamp2=tick(z.p)
            if parts:q=z.call(0,a,left,g,b,h,e,d)
            _,u,_,p,pay,stats=q[:6];assert u!='inf'and p
            cost,targets,den,length=boundary(a,g,h,b,e,d,p)
            assert cost==pay and length==len(p)
            dispatch=elapsed(stamp2,z.p)
            timer=tick()[0]
            for act in p:
                m=f['menu'].index(act);tape.append(m)
                f,=lab(actions=[m]);v.append(f)
            step=tick()[0]-timer
            part=dict(t=left,start=[g,h,b,e,d],p=p,pay=cost,upper=u,dispatch=dispatch,step=step)
            parts.append(part)
            if not targets or 'board'not in f:break
            e,d=targets[0][4:6]
            if targets[0][0]:
                left-=1;assert left>0
                g,h,b=see(a,f,[y[1]for y in targets],b)
                branch=next(j for j,y in enumerate(targets)if y[1]==g)
            else:
                h=counts(f['board']['hand']);b=counts(f['board']['bag'],True)
                [branch]=[j for j,y in enumerate(targets)if y[2:4]==(b,h)]
                g=targets[branch][1]
            part.update(branch=branch,weight=[targets[branch][-1],den])
        data.update(tape=tape,fallback=False,parts=parts)
    data.update(wall=tick()[0]-st[0],cpu=sum(x['cpu']for x in curve)+sum(x['dispatch']['cpu']for x in data['parts'])+meter(lab.p)[0]-t0+data.get('fb_cpu',0))
    v2=lab(seed=n,init=True,actions=data['tape']);c=Counter();g,l,H=replay(n,v2,c)
    if path:assert v==v2
    data.update(loss=l,win=c['win'],digest=sha(raw(v2)))
    return data
def schedule():
    plan=read(K/'lock.json')['confirmation_lock']['time_trials']['representatives']
    for s,i,k,h in read(K/'design.json')['online']:
        for a in plan[str(i)]:
            opts=['P','W','B3','B5','E3','action','state']+(['E1','E2','E4']if i==0 else [])
            j=(a+s)%len(opts)
            for level in opts[j:]+opts[:j]:yield s,i,a,level
def name(s,i,a,level):return K/f'online/{cell(i,a)}-{s}-{level}.gz'
def test(group):
    setup=tick();host.boot(K/f'online-host/{group}-{time.time_ns()}');checklock()
    lab=Lab();procs={}
    for level in ['P','W','B3']:run(lab,0,1,9090,level,procs)
    put(K/f'warm/{group}-{os.getpid()}.json',dict(clock=time.get_clock_info('perf_counter').resolution,**elapsed(setup)))
    for s,i,a,level in schedule():
        if str(i)not in group.split(','):continue
        f=name(s,i,a,level)
        if f.is_file():continue
        while avail()<2.2e9:time.sleep(10)
        y=run(lab,i,a,s,level,procs)
        put(f,y)
        print(i,a,s,level,round(y['wall']/1e6,2),y.get('limit',''),now(),flush=True)
        if i in (7,19)and level not in ('P','W'):
            for u in procs.values():u.close()
            procs={}
    lab.close()
    for u in procs.values():u.close()
if __name__=='__main__':test(sys.argv[1])
