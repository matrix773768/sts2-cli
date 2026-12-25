"""Independent lower calculation plus physical-index Fraction reconstruction of the full witness."""
from pilot import *
import gc
class Reverse:
    def __init__(self):self.p=subprocess.Popen([K/'build/r17/dp.exe'],stdin=-1,stdout=-1)
    def cell(self,a,gs,t):
        out={};st=tick(self.p)
        for j,g in enumerate(gs):
            self.p.stdin.write((' '.join(map(str,[int(not j),a,t,*g,*deck(a)]))+'\n').encode());self.p.stdin.flush()
            l,d,*stats=self.p.stdout.readline().split()
            out[rid(g)]=str(F(int(l,16),int(d,16)))
        return dict(v=out,counts=list(map(int,stats)),**elapsed(st,self.p))
    def close(self):
        self.p.stdin.close();assert self.p.wait()==0
if __name__=='__main__':
    z=Reverse()
    for a,t in [(1,7),(7,7),(10,10),(19,9)]:
        r=z.cell(a,roots(0),t)
        print(a,t,r['counts'],r['wall'],flush=True)
        q=read(K/f'pilot/{"second"if a==10 else "first"}/{cell(0,a)}-1.json')[-1]
        assert all(r['v'][k]==l==u for k,(l,u,m)in q['v'].items())
        put(K/f'pilot/reader/{a}.json',r)
    z.close()
