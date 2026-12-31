"""Optimal-continuation decomposition at the actually reached T and historical P states.
No phase or graph identifier is visible to the C actor. Old integer engine is for pricing only.
"""
from review_t import *
from applications import key,decks,zones
from contextlib import closing
from functools import lru_cache
class Exact:
    def __init__(self,i,a,h):
        self.op=op=engine(i);self.i=i;self.a=a;self.h=h;self.fresh=True
        assert i<5
        self.label='k'+str(op.width(a,h))
        self.reader=op.DP(self.label)
        self.engine_sha=digest(op.K/f'build/{self.label}/dp.exe')
        self.c=subprocess.Popen([W/'dev1.exe','ask',str(i),str(a),'0','0','12','0','C21'],stdin=-1,stdout=-1)
        self.all=lru_cache(70000)(self.all_)
    def close(self):
        self.reader.close()
        self.c.stdin.close();assert self.c.wait()==0
        self.all.cache_clear()
    def all_(self,e):
        hp,m,s,w,q,v,f=e[:7]
        g=(self.i,hp,0,v,0,m,s,w,q,0,f)
        h,b=e[7:17],e[17:27];en,d=e[-2:]
        l,u,_,p,c,st,menu,_=self.reader.call(int(self.fresh),self.a,self.h,g,b,h,en,d,True)
        self.fresh=False
        self.c.stdin.write((' '.join(map(str,e))+'\n').encode());self.c.stdin.flush()
        chosen=self.c.stdout.readline().decode().split(':')[0]
        w=int(''.join('%x'%'_s_b_deh_i_p_rfV'.index(t)for t in chosen),16)
        assert l==u,('value',l,u,e)
        return F(l),{asnum(k):v for k,v in menu.items()},w,asnum(p)
    def decompose(self,e,x,words):
        val,m,y,gold=self.all(tuple(e))
        assert x in m and y in m and all(k in m for k in words) and x in words
        def exact(j):
            _,l,u=m[j]
            assert l==u,(j,l,u,e)
            return F(l)-val
        left,right=exact(x),exact(y)
        lo=min(F(m[w][1])for w in words)
        hi=min(F(m[w][2])if m[w][2]!='inf'else math.inf for w in words)
        assert val<=lo==hi<=left+val
        return left,right,lo-val,y,gold,m[x][0]
def prices(i,a,hp,tag,q):
    stem=W/f'{tag}-{i}-{a}-{hp}'
    prefix=stem.with_suffix('.menu')
    if prefix.exists():
        u=read(prefix);assert u['gap']==read(stem.with_suffix('.audit'))['gap']
        return u
    audit=read(stem.with_suffix('.audit'))
    with gzip.open(stem.with_suffix('.gz'))as f:
        header=orjson.loads(next(f));edges={x:(fee,n,out)for x,_,_,_,fee,_,n,out,_ in map(orjson.loads,f)}
    with gzip.open(stem.with_suffix('.keys.gz'))as f:maps={x:(s,k,l)for x,s,k,l in map(orjson.loads,f)}
    assert len(maps)==len(edges)==audit['n']
    pending=Counter()
    for x,w,d in header['opens']:pending[x]+=F(w,d)
    reach=Counter()
    for _ in range(70):
        if not pending:break
        nxt=Counter()
        for x,p in pending.items():
            reach[x]+=p
            fee,n,out=edges[x]
            for w,y in out:
                if y>=0:nxt[y]+=p*w/n
        pending=nxt
    assert not pending and len(reach)==len(maps)
    gap=miss=fixed=broken=edited=F(0)
    errs=Counter()
    detail=[]
    for j,(x,p)in enumerate(reach.items()):
        if j%500==0:ready(False)
        s,k,menu=maps[x]
        r,z,l,y,o,paid=q.decompose(s,k,menu)
        assert edges[x][0]==paid
        loss,improvement=p*r,p*(r-z)
        gap+=loss;miss+=p*l
        fixed+=max(0,improvement);broken+=max(0,-improvement)
        if k!=y:edited+=p
        errs.update(nodes=1,options=len(menu),wrong=int(r>0),omitted=int(l>0),different=int(k!=y))
        if r or z:
            detail.append([x,s,str(p),k,menu,y,o,str(r),str(z),str(l),str(improvement)])
    assert str(gap)==audit['gap'],(gap,audit)
    output=stem.with_suffix('.menu.gz')
    with gzip.open(output,'wb',compresslevel=3)as f:
        for u in detail:f.write(orjson.dumps(u)+b'\n')
    result=dict(i=i,a=a,hp=hp,depth=q.h,engine=q.engine_sha,gap=str(gap),miss=str(miss),rank=str(gap-miss),
        visits=str(sum(reach.values())),edited=str(edited),fixed=str(fixed),broken=str(broken),sha=digest(output),**errs)
    dump(prefix,result)
    print(i,a,hp,errs,tuple(round(float(t),6)for t in (gap,miss,fixed,broken)),flush=True)
    return result
def hist(i,a,q):
    out=[]
    for j,x in enumerate(u for u in json.load(gzip.open(key(i,a)))if u['arm']=='P'):
        for k,u in enumerate(x['log']):
            s=coords(u['start'])
            v=asnum(u['act'])
            r,z,l,y,o,c=q.decompose(s,v,[v])
            assert r==F(u['lo'])==F(u['hi']) and c==u['paid']
            hit='complete' if u['complete'] else 'prefix' if u['prefix'] else 'unknown' if u['pool'] in ('none','unknown')else 'absent'
            out.append(dict(i=i,a=a,j=j,at=k,kind=hit,menu=u['pool'],r=float(r),z=float(z),changed=int(v!=y),oracle=o,actual=v,C21=y))
    save(W/f'menu-P-{i}-{a}.csv',out)
def go(i,a):
    tag='tdev'if i==0 else 'app'
    ready()
    h=16
    with closing(Exact(i,a,h))as reader:
        for hp in map(int,health(i,a).split(',')):
            prices(i,a,hp,tag,reader)
        hist(i,a,reader)
def queue():
    for i,a in [(0,7),(0,1),(0,10)]+[(i,a)for a in [0,1,7,6,3,12,4,9,10]for i in zones]:
        tag='tdev'if i==0 else 'app'
        if all((W/f'{tag}-{i}-{a}-{hp}.audit').exists()for hp in health(i,a).split(',')):
            if (W/f'menu-P-{i}-{a}.csv').exists():continue
            log=W/f'menu-price-{i}-{a}.log'
            with log.open('a')as f:
                v=subprocess.run([sys.executable,'-B',__file__,str(i),str(a)],stdout=f,stderr=subprocess.STDOUT)
            print(i,a,v.returncode,flush=True)
if __name__=='__main__':
    if len(sys.argv)==1:queue()
    else:go(*map(int,sys.argv[1:]))
