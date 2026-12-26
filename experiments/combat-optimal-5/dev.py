from live5 import *
sys.path.append(str(R/'experiments/outer-replay-0'))
from rp_worlds import identity
def reserved():
    reg=set(read(J/'exclude.gz'))
    for n in list(reg):
        if 0<=n<=2**32-1:
            reg.add(identity(n)['low32'])
    return reg
def plan(tag,domain,per):
    assert domain in ['development','validation']
    old=reserved();ss=masters(domain)
    # First four developer roots are used for smoke. They belong only to that study.
    if domain=='development':
        for _ in ORDER:next(ss)
    out=[]
    for j in range(per):
        for i in ORDER:
            for s in ss:
                u=identity(s)['low32']
                if u in old or s in old:continue
                old.update((u,s));break
            out.append([s,i])
    store(f'dev/{tag}/plan.json',out)
def devbase(lab,n,i,a,arm):
    f=lab.start(n);g=origin(i,a,f)
    t=time.perf_counter_ns();st=host.live.arena.cpu()
    w,c=host.play(n,arm)
    cpu=host.live.arena.cpu()-st;wall=time.perf_counter_ns()-t
    assert w['audit_root_public']['board']==f['board'] and w['world']==n and not w['por']['counts'][0]
    assert w['por']['cap']==(192 if arm=='P'else 2816)
    frames=lab(seed=n,init=True,actions=w['tape']);cnt=Counter()
    r,l,H=replay(n,frames,cnt)
    assert r==g and frames[0]==f and w['settled'][0]['hp']==frames[-1]['settled']
    return dict(n=n,i=i,a=a,root=rid(g),loss=l,c=cnt,tape=w['tape'],digest=sha(raw(frames)),init=sha(raw(f)),wall=wall,cpu=cpu,timer=c)
def recipe(arm,i,a):
    if arm=='G6':
        depth=6 if (i==0 or a not in (4,10,22))else 5
        return config(depth,work=2000000)
    if arm.startswith('V'):return config(int(arm[-1]),work=1400000,after_draw=True)
    if arm.startswith('J'):return config(int(arm[-1]),work=1400000,maxold=int(arm[-1])-2)
    if arm.startswith('L'):return config(int(arm[-1]),work=1400000,model=1)
    if arm.startswith('A'):return config(int(arm[-1]),work=1400000,roll=False)
    if arm.startswith('F'):return config(int(arm[-1]),work=1400000)
    return config(int(arm[-1]),roll=arm[0]=='R')
def batch(tag,backend,arms,n,j):
    d=J/'dev'/tag
    if any(y in ('P','W')for y in arms):boot('dev')
    lab=Lab();pl=Roll(backend)
    for m,(s,i) in enumerate(read(d/'plan.json')):
        if m%n!=j:continue
        for a in DECK:
            k=seed(s,i,a)
            for arm in arms if (s+a)%2 else reversed(arms):
                path=d/arm/f'{k}.gz'
                if path.exists():continue
                x=devbase(lab,k,i,a,arm)if arm in ('P','W')else short(lab,pl,k,i,a,recipe(arm,i,a))
                store(path,x)
        if m%(8*n)<n:print(tag,j,m,now(),meter()[1],meter(pl.p)[1],flush=True)
    lab.close();pl.close()
def run(tag,backend,arms,n):
    safe(8e9)
    v=[subprocess.Popen([sys.executable,'-B',__file__,'part',tag,backend,arms,str(n),str(j)])for j in range(n)]
    assert not any([p.wait()for p in v])
    print('done',now())
if __name__=='__main__':
    cmd,*args=sys.argv[1:]
    if cmd=='plan':plan(*args[:2],int(args[2]))
    if cmd=='go':run(*args[:3],int(args[3]))
    if cmd=='part':batch(*args[:2],args[2].split(','),*map(int,args[3:]))
