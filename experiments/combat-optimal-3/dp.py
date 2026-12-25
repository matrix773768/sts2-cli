from base import *
from metrics import *
from functools import cache
from itertools import permutations,product,combinations
LET='SDBCHIPRFV'
ACT=['','S0','S1','B0','B1','D','E','H0','H1','I0','I1','P0','P1','R','F','V']
Z=(0,)*10
def word(n):return tuple(ACT[int(v,16)]for v in format(int(n),'x'))if int(n)else ()
def show(seq):return ' '.join(seq)
def hand(b):return ''.join(x*n for x,n in zip(LET,b))
def sub(x,y):return tuple(a-b for a,b in zip(x,y))
def change(h,j,n):
    x=list(h);x[j]+=n;assert x[j]>=0;return tuple(x)
def deck(a):
    return (5,4,int(a!=28),1)+tuple(COMB[a].count(j)for j in range(6))
def scale(a):
    n=deck(a)[6]+deck(a)[7];return 2520**(3 if n==2 else n)
def width(a,t):return 8 if (720720*scale(a))**t*100000<2**512 else 16 if (720720*scale(a))**t*100000<2**1024 else 24
def state(i,h,m=0):
    return (i,*h,*([0]*(2-len(h))),0,0,m,0,0,0,0,0)
def roots(i):
    if i<5:
        l=[range(58,60),range(44,49),range(47,50),range(40,43),range(41,43)][i]
        return [state(i,[hp])for hp in l]
    return [state(i,h,m)for h in permutations({5:range(22,27),6:range(27,30),7:range(44,49)}[i],2)for m in range(3 if i==6 else 1)]
def rid(g):return '.'.join(map(str,[g[0],g[1]]+([g[2]]if g[0]>=5 else[])+[g[5]]))
def fn(x,k):return 'inf'if x==b'-'else str(F(int(x,16),k))
class DP:
    def __init__(self,label='k8'):
        self.p=subprocess.Popen([K/f'build/{label}/dp.exe'],stdin=-1,stdout=-1)
    def call(self,mode,a,t,g,b=None,h=None,e=3,d=0,full=False):
        r=[mode,a,t,*g,*(b if b is not None else deck(a))]
        if h is not None:r.extend([*h,e,d,int(full)])
        self.p.stdin.write((' '.join(map(str,r))+'\n').encode());self.p.stdin.flush()
        v=self.p.stdout.readline().split()
        assert len(v)>=18,(r,v)
        k=int(v[3],16)
        opts={word(v[j].decode()):(int(v[j+1]),fn(v[j+2],k),fn(v[j+3],k)) for j in range(18,len(v),4)}
        return [fn(x,k)for x in v[:3]]+[word(v[4].decode()),int(v[5]),list(map(int,v[6:18])),opts,k.bit_length()]
    def close(self):self.p.stdin.close();assert self.p.wait()==0
def layer(z,i,a,t,mode=1):
    vals={};s=tick(z.p);ns=0
    for j,g in enumerate(roots(i)):
        lo,hi,m,_,_,stats,_,bits=z.call(0 if j else mode,a,t,g)
        vals[rid(g)]=[lo,hi,m];ns+=stats[-1]
    return dict(t=t,v=vals,stats=stats[:-1],bits=bits,ns=ns,**elapsed(s,z.p))
def ok(r):return all(l==u and m=='0'for l,u,m in r['v'].values())
