from nativecheck import *
import host
def rotate(xs,k):
    j=k%len(xs)
    return xs[j:]+xs[:j]
bench=[0,1,7,10,19,22]
def speed(tag):
    folder=K/'timing'/tag
    design=read(K/'design.json')['speed']
    ts={a:read(file(0,a))['t']for a in bench}
    z=DP('k8');lab=Lab()
    for mode in (1,3):layer(z,0,19,6,mode)
    runs=[]
    for j in range(5):
        for a in rotate(bench,5*j):
            for mode,t in rotate([(1,6),(3,6)],j+a):
                u=layer(z,0,a,t,mode)
                runs.append(dict(rep=j,a=a,mode=mode,**u))
    for a in bench:
        assert len({raw(x['v'])for x in runs if x['a']==a and x['t']==6})==1
    put(folder/'serial.json',runs)
    print('sequential',len(runs),now(),flush=True)
    z.close();z=DP('k16')
    host.boot(folder/'runtime')
    def run(a,n,arm):
        if arm!='Exact':
            w,u=host.play(n,arm);assert w['status']=='BattleVictory'
            return dict(wall=round(u['wall']*1e9),cpu=u['cpu'],tape=w['tape'],policy=u['ns'])
        parts=[]
        def solve(t,g,b,h,e,d):
            st=tick(z.p)
            l,u,m,path,c,stats,*_=z.call(int(not parts),a,t,g,b,h,e,d)
            parts.append(dict(ns=stats[-1],**elapsed(st,z.p)));assert l==u
            return path,c,l
        st=tick(z.p);pre=meter(lab.p)[0]
        v,tape,steps=execute(lab,0,a,n,solve,ts[a])
        u=elapsed(st,z.p);u['cpu']+=meter(lab.p)[0]-pre
        check=Counter();replay(n,v,check);assert check['win']
        return dict(**u,tape=tape,parts=parts,policy=sum(x['ns']for x in parts))
    arms=['P','W','Exact']
    for arm in arms:run(19,seed(1,0,19),arm)
    fights=[]
    for j in range(3):
        for a in rotate(bench,4*j):
            for s,i,k,_ in design:
                if i:continue
                n=seed(s,0,a)
                for arm in rotate(arms,j+a+s):
                    fights.append(dict(n=n,arm=arm,a=a,rep=j,**run(a,n,arm)))
        print('rotation',j,now(),flush=True)
    assert len({(r['n'],r['arm'],tuple(r['tape']))for r in fights})==len(bench)*len(design)*3
    put(folder/'online.json',fights)
    lab.close();z.close()
if __name__=='__main__':speed(sys.argv[1])
