from delta import *
class Reverse:
    def __init__(self,tag='r17'):self.p=subprocess.Popen([K/f'build/{tag}/dp.exe'],stdin=-1,stdout=-1)
    def cell(self,a,gs,t):
        out={};st=tick(self.p)
        for j,g in enumerate(gs):
            self.p.stdin.write((' '.join(map(str,[int(not j),a,t,*g,*deck(a)]))+'\n').encode());self.p.stdin.flush()
            l,d,*stats=self.p.stdout.readline().split()
            out[rid(g)]=str(F(int(l,16),int(d,16)))
        return dict(v=out,counts=list(map(int,stats)),**elapsed(st,self.p))
    def close(self):
        self.p.stdin.close();assert self.p.wait()==0
def check_graph(doc,values):
    i,a,t=doc['i'],doc['a'],doc['t'];z={};used=set();extra_count=0
    for dt,g,b,h,e,d,k,p,w in doc['graph']:
        key=dt,tuple(g),tuple(b),tuple(h),e,d
        assert key not in z
        z[key]=(tuple(k),p,F(w))
    @cache
    def follow(dt,g,b,h=None,e=3,d=0):
        nonlocal extra_count
        assert dt>0
        if h is None:
            opts,n=draws(a,g[-1],b)
            return sum((w*follow(dt,g,r,hh)for hh,r,w in opts),F(0))/n
        key=dt,g,b,h,e,d;used.add(key);seq,cost,value=z[key]
        pay,ns,n,length=boundary(a,g,h,b,e,d,seq)
        assert cost==pay and len(seq)==length
        if ns:assert sum(x[-1]for x in ns)==n
        if ns and not ns[0][0]:extra_count+=1
        y=sum((w*follow(dt-l,s,r,h2,u,k)for l,s,r,h2,u,k,w in ns),F(0))/n
        assert cost+y==value
        return value
    op=doc['op'];first,n=draws(a,0,deck(a))
    for g in roots(i):
        r=rid(g)
        assert str(follow(t,g,deck(a)))==values[r]
        for h,b,p in first:
            y=op[r+'/'+hand(h)]
            assert (tuple(y['pick']),y['c'],F(y['value']))==z[t,g,b,h,3,0]
            menu={tuple(k)for k,c,l,u in y['menu']}
            assert menu==set(segments(a,g,h))
            for seq,c,l,u in y['menu']:
                assert F(l)>=F(y['value']) and (u=='inf'or F(u)>=F(l))
                c0,ns,n1,ln=boundary(a,g,h,b,3,0,seq)
                assert c0==c and ln==len(seq)
                if seq==y['pick']:assert u==l==y['value']
    assert len(z)==len(used)
    follow.cache_clear()
    return len(z),extra_count
