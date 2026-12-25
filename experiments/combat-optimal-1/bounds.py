from rules import *
RND=2**34
# No small slime can begin vulnerable. Thresholds below 17 are 6,8,12,14.
def reduced(g):
    i,h,v,m,s,w,q=g;l,y,t=h if i<9 else h[::-1]
    return (12 if l==12 else 13 if l<=14 else 15,y,8 if t==8 else 9,m,int(i%2==0))
class Slime:
    def __init__(self,label='s2'):
        self.p=subprocess.Popen([K/f'build/{label}/dp.exe'],stdin=-1,stdout=-1)
    def query(self,t,g,h=None,mode=0):
        r=[mode,8000000,t,*g]
        if h:r.extend(h[:4])
        self.p.stdin.write((' '.join(map(str,r))+'\n').encode());self.p.stdin.flush()
        row=list(map(int,self.p.stdout.readline().split()))
        assert len(row)==13 and row[0]<=row[1],row
        return row
    def close(self):
        self.p.stdin.close();assert self.p.wait()==0
def chunk(name,t,twig,indices=None,rev=False):
    z=Slime()
    groups=sorted({reduced(g)for g,p in roots(7)if reduced(g)[-1]==twig},reverse=rev)
    print(now(),name,t,twig,len(groups),flush=True)
    first=1
    for j,g in enumerate(groups):
        if indices and j not in indices:continue
        p=K/f'results/{name}/{t}/'
        f=p/('-'.join(map(str,g))+'.gz')
        if f.exists():continue
        st=time.perf_counter()
        a=z.query(t,g,mode=first)
        if a[2]:a=z.query(t,g,mode=1)
        assert not a[2],a
        hres={};lo=hi=0
        for h,b,w in draws(BASE)[0]:
            v=z.query(t,g,h)
            assert not v[2]
            hres[hands(h)]=v[:2];lo+=w*v[0];hi+=w*v[1]
        assert a[:2]==[lo//462,(hi+461)//462]
        put(f,dict(row=a,group=g,h=hres,seconds=time.perf_counter()-st))
        if j%8==0:print(now(),j,a[:4],a[-1],flush=True)
        first=0
    z.close()
if __name__=='__main__':
    for t in map(int,sys.argv[2]):
        for twig in map(int,sys.argv[3]):chunk(sys.argv[1],t,twig,rev=len(sys.argv)>4)
