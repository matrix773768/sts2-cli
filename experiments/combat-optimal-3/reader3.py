"""Independent lower calculation plus physical-index Fraction reconstruction of the full witness."""
from prove3 import *
import gc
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
def verify(i,a,z):
    f=file(i,a);doc=read(f)
    assert (i,a)==(doc['i'],doc['a'])and doc['lock']==hashfile(K/'lock.json')
    values={k:y[0]for k,y in doc['layers'][-1]['v'].items()}
    assert ok(doc['layers'][-1])
    for r,q in zip(doc['layers'],doc['layers'][1:]):
        for k,(l,u,m)in q['v'].items():
            left,right,_=r['v'][k];assert F(l)>=F(left)
            assert right=='inf'or u!='inf'and F(u)<=F(right)
    w=z.cell(a,roots(i),doc['t'])
    assert w['v']==values,(cell(i,a),w['v'],values)
    tm=tick();num,x=check_graph(doc,values)
    res=dict(sha=hashfile(f),reader=w,witness=num,reveals=x,t=doc['t'],**elapsed(tm))
    return res
def review(i,a):return OUT/f'reader/{cell(i,a)}.json'

def main(idx,n,kind):
    todo=order() if kind=='A'else [(7,x)for x in (0,1,2,4)]if kind=='B'else [(0,x)for x in (29,30,31)]if kind=='T'else [(4,22)]
    todo=todo[idx::n]
    wait=0
    while todo:
        for i,a in todo[:]:
            if (OUT/f'unresolved/{cell(i,a)}.gz').exists():todo.remove((i,a));continue
            if not file(i,a).exists():continue
            todo.remove((i,a))
            if review(i,a).is_file():continue
            t=read(file(i,a))['t']
            z=Reverse('r17'if (1441440*scale(a))**t*100000<2**1088 else 'r25')
            result=verify(i,a,z);z.close();put(review(i,a),result)
            print(cell(i,a),result['t'],result['witness'],round(result['reader']['wall']/1e9,2),now(),flush=True)
            gc.collect();wait=0
        if todo:
            time.sleep(4);wait+=1
            if wait>240:return
if __name__=='__main__':main(int(sys.argv[1]),int(sys.argv[2]),sys.argv[3])
