from rules import *
LABEL='f1'
C='-123456'
ACT=['','S0','S1','B0','B1','D','E']
def code(seq):return int(''.join(str(ACT.index(a))for a in seq))
def word(x):return tuple(ACT[int(v)]for v in str(x))if x else ()
def atom(y,k):return 'inf'if y==2**128-1 else str(F(y,k))
class Solver:
    def __init__(self,label=LABEL):
        self.p=subprocess.Popen([K/f'build/{label}/dp.exe'],stdin=-1,stdout=-1)
    def __call__(self,reset,t,g,b=BASE,h=None,a=None):
        i,hp,v,m,s,w,q=g;assert i<=6 and s>=0
        r=[reset,t,i,hp[0],hp[1]if i>=5 else 0,v[0],v[1]if i>=5 else 0,m,s,w,q,*b[:4]]
        if h:r.extend(h[:4])
        if a:r.append(code(a))
        self.p.stdin.write((' '.join(map(str,r))+'\n').encode());self.p.stdin.flush()
        l,u,m,k,y,c,*stats=map(int,self.p.stdout.readline().split())
        return [atom(l,k),atom(u,k),atom(m,k),word(y),c,stats]
    def close(self):
        self.p.stdin.close();assert self.p.wait()==0
def pilot():
    lab=Solver()
    for i in range(7):
        ref=read(K/('pilot/multi/'if i else 'pilot/t1/')/(str(i)+'.json'))[-1]
        for opt in [1,2]:
            vals={};first=True;wall=time.perf_counter()
            for g,_ in roots(i):
                a=lab(opt if first else 0,ref['t'],g);first=False
                vals[ident(g)]=a[:2]
                assert vals[ident(g)]==ref['roots'][ident(g)],(g,a,ref['roots'][ident(g)])
            print(i,opt,round(time.perf_counter()-wall,4),a[-1],flush=True)
    lab.close()
if __name__=='__main__':pilot()
