from site5 import *
import ctypes,traceback
Q=5354228880000
INF=(1<<64)-1
TAG='proto'
def cpu(p):
    times=(ctypes.c_ulonglong*4)()
    assert ctypes.windll.kernel32.GetProcessTimes(ctypes.c_void_p(int(p._handle)),*[ctypes.byref(times,8*i)for i in range(4)])
    return (times[2]+times[3])*100
@contextmanager
def serve(tag=TAG):
    d=OUT/'build'/tag
    f=d/'serve.exe'
    assert digest(f)==get(d/'meta.json')['sha']
    with subprocess.Popen([f,G1],stdin=-1,stdout=-1,env=dict(os.environ,MODELS_N5=old.weights(MODELS),RUST_MIN_STACK='16777216'))as p:
        try:yield p
        finally:
            if p.poll()is None:p.stdin.close()
            if p.wait():print('service exit',p.returncode)
def battle(p,r,k,arm='E',gate=1,mode=1,levels=3,tries=3):
    t=cpu(p)
    x=old.ask(p,r,'end5',[*old.cfg(*CONF[arm]),gate,mode,levels,tries,k])
    x['cpu']=cpu(p)-t
    return x
def band(p,r,s,levels=3,dump=0):
    v=old.ask(p,r,'probe5',[*s,levels,dump])
    assert v['O'][0][0]==Q
    return v
def path(z):return list(z[1].to_bytes(z[2],'little'))
def flat(v):return sum((path(z)for z in v['T']),[])
def first(v,bit=2):return next((z[0]for z in v['T']if z[5]&bit),None)
def control(v):return next((z[0]for z in v['T']if z[4]==1),None)
def valid(v,mode=1):
    assert old.check(v) and len(v['B'])==1
    paid=turn=0;take=control(v);seq=v.get('K',[])
    assert len(seq)==(len(v['T'])-take if take!=None else 0)
    for j,z in enumerate(v['T']):
        assert z[0]==j and len(z)==18 and z[7]==turn+1
        assert z[16]==(v['B'][0][2]if j+1==len(v['T'])else v['T'][j+1][14])
        turn+=z[11];paid+=z[3]
        assert z[4]==(0 if take==None or j<take else 1 if j==take else 2)
        if z[4]:
            a=seq[j-take];assert a[0]==j and z[2]==1 and a[4]<INF and a[8]==z[10]
            if j>take:assert a[1]==seq[j-take-1][1]-1 and a[2]==seq[j-take-1][2]-v['T'][j-1][11]
    assert v['B'][0][0]==paid
    for z in v.get('J',[]):
        j,tries,reason,l,u,first_,worst,n,total,sel,ns=z
        assert l<=u
        if reason==0:
            assert j==take and u<INF and u-l<=(0 if mode==1 else Q//4)
            assert sum(x[3]for x in v['T'][j:])<=worst
        else:assert not v['T'][j][4]
def same(base,x):
    h=control(x)
    assert x['T'][0][14]==base['T'][0][14]
    for z,b in zip(x['T'][:h],base['T'],strict=False):assert z[:6]+z[7:]==b[:6]+b[7:]
    if h==None:assert x['B']==base['B'] and len(x['T'])==len(base['T'])
    else:assert x['T'][h][14]==base['T'][h][14]
def replay(p,r,k,v):
    tr=old.ask(p,r,'trace',[k,*sum(old.tape(v),[])])
    assert tr['C']==[[z[3],z[15]]for z in v['T']] and tr['B']==[v['B'][0][1:3]]
    return tr['S']
def pilot():
    pins();at=elapsed()
    with serve()as p, old.serve('v35p')as trace:
        for j in [76,609]:
            r=get(f'legacy/{j}.json');r['state']=r['s']
            y=band(p,r,r['s'],3,1)
            print(j,y['O'],len(y.get('V',[])))
            save(f'pilot/t{j}.gz',y)
        for i,r in enumerate(group('dev')[:12]):
            ref=get(f'pilot/base/{i}.gz');k=ref['k']
            games={}
            for name,a in dict(B=(1,0),zero=(1,1,0),simple=(0,1),X=(1,1),Y=(1,2),early=(2,1)).items():
                v=battle(p,r,k,'E',*a);valid(v,a[1]);games[name]=v
                if name=='B':
                    assert old.tape(v)==old.tape(ref['v'])and v['B']==ref['v']['B']
                    assert replay(trace,r,k,v)==[u['s']for u in old.roots(ref['v'])]
                else:same(games['B'],v);replay(trace,r,k,v)
                if name=='zero':assert all(z[2]==1 for z in v.get('J',[]))
            other=[band(p,r,q['s'])for q in ref['records']]
            save(f'pilot/dev/{i}.gz',dict(i=i,k=k,games=games,other=other))
            print(i,[(n,v['B'][0][0],control(v),max((z[10]for z in v['T']),default=0),round(v['wall']/1e6))for n,v in games.items()if n!='zero'])
    print('total',elapsed()-at)
if __name__=='__main__':pilot()
