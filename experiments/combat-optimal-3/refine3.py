from decide3 import *
from cycles import split
def extra_file(i,a):return OUT/f'fine/{cell(i,a)}.gz'
def finalfile(i,a):
    f=extra_file(i,a)
    return f if f.exists()else decision(i,a)
class Correct(Query):
    def __init__(self):
        super().__init__(4,22,10)
        assert read(OUT/'upper.json')['sha']==hashfile(file(4,22))and read(OUT/'lower.json')['sha']==hashfile(OUT/'potential.gz')
        graph=read(file(4,22))['graph']
        self.known={(tuple(g),tuple(r),tuple(h),e,d):F(v)for t,g,r,h,e,d,k,p,v in graph}
        self.tail=cache(self.tail0)
    def tail0(self,k,depth):
        if k in self.known:return self.known[k],self.known[k]
        g,b,h,e,d=k
        l,u,_,_,_,_,_,_=self.dp.call(0,22,self.t,g,b,h,e,d)
        if l==u or not depth:return F(l),hi(u)
        if h is None:return self.follow(k,(),depth)
        m=self.dp.call(0,22,self.t,g,b,h,e,d,True)[6]
        vals=[(F(x),F(y))if x==y else self.follow(k,p,depth)for p,(_,x,y)in m.items()if F(x)<=hi(u)]
        return min(x for x,y in vals),min(y for x,y in vals)
    def follow(self,k,p,depth):
        c,edges,n=split(22,k,p);l=u=F(c)
        for child,w in edges:
            x,y=self.tail(child,depth-(child[2]is None))
            l+=x*w/n;u+=y*w/n
        return l,u
    def query(self,g,h,b,e,d):
        val,up,path,c,menu=super().query(g,h,b,e,d)
        for p,(cost,l,u)in list(menu.items()):
            if l!=u:
                x,y=self.follow((g,b,h,e,d),p,3)
                menu[p]=(cost,max(l,x),min(u,y))
                assert menu[p][1]<=menu[p][2]
        v=min(x[1]for x in menu.values());u=min(x[2]for x in menu.values())
        path=min(menu,key=lambda k:menu[k][2]);assert val<=v<=u<=up
        if (g,b,h,e,d)in self.known:
            exact=self.known[g,b,h,e,d];assert v<=exact<=u;v=u=exact
        return v,u,path,menu[path][0],menu
def improve(i,a,lab):
    rows=read(decision(i,a));base=sum(not p['resolved']for row in rows for p in row['log'])
    if not base or extra_file(i,a).exists():return
    q=Correct()if (i,a)==(4,22)else Query(i,a,min(max(read(file(i,a))['t']+2,16),26))
    for row in rows:
        master=row['master'];w=read(rawfile(i,a,master))[row['arm']]
        frames=None
        for j,p in enumerate(row['log']):
            if p['resolved']:continue
            if frames is None:frames=lab(seed=w['world'],init=True,actions=w['tape'])
            g,h,b,e,d=p['start']
            r=q.row(w,frames,p['off'],(tuple(g),tuple(h),tuple(b),e,d),tuple(p['act']),p['paid'],{v['step']:v for v in w['log']})
            assert F(p['lo'])<=F(r['lo'])<=hi(r['hi'])<=hi(p['hi'])
            p.update(r,refined=q.t)
    q.close()
    rest=sum(not p['resolved']for row in rows for p in row['log'])
    put(extra_file(i,a),rows)
    print(i,a,base,rest,now(),flush=True)
if __name__=='__main__':
    l=Lab()
    for i,a in cases():
        if decision(i,a).exists():improve(i,a,l)
    l.close()
