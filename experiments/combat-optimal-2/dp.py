from base import *
from metrics import *
from functools import cache
from itertools import permutations,product,combinations
LET='SDBCA'
ACT=['','S0','S1','B0','B1','D','E','A0','A1','A']
Z=(0,)*5
def word(n):return tuple(ACT[int(v)]for v in str(n))if int(n)else ()
def show(seq):return ' '.join(seq)
def hand(b):return ''.join(x*n for x,n in zip(LET,b))
def sub(x,y):return tuple(a-b for a,b in zip(x,y))
def change(h,j,n):
    x=list(h);x[j]+=n;assert x[j]>=0;return tuple(x)
def deck(a):
    b=[5,4,1,1,int(a in (1,2,3) or a>=7)]
    if 1<=a<=6:b[(a-1)%3]-=1
    return tuple(b)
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
    def __init__(self,label='k1'):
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
def pilot(tag,items):
    z=DP()
    for i,a,tt in items:
        rows=[]
        for t in tt:
            r=layer(z,i,a,t);rows.append(r)
            print(cell(i,a),t,round(r['ns']/1e9,3),r['stats'][9],r['stats'][7],list(r['v'].values())[0][:2],ok(r),flush=True)
            if ok(r):break
        put(K/f'pilot/{tag}/{cell(i,a)}.json',rows)
    z.close()
if __name__=='__main__':
    v=sys.argv[1];items=[]
    if v=='D0':items=[(i,0,[t])for i,t in enumerate((8,8,8,10,8,9,8))]
    elif v=='fuzzy':items=[(0,a,range(6,13))for a in [1,2,3,4,5,6,9,10,7,8,11,12]]
    else:items=[(int(i),int(a),list(map(int,sys.argv[4].split(','))))for i in sys.argv[2]for a in sys.argv[3].split(',')]
    pilot(v,items)
