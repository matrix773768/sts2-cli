"""Full support on a preselected development panel. Keep failures and untouched continuations."""
from patch7 import *
from opportunity7 import sub
def select():
    pins();dt=[];seen=set();rows=group('pilot')
    for k in range(8):
        for i in range(24):
            q=get(f'scan/{i}-{k}.gz')
            for b in (24,58):
                v=q['games'][str(b)]
                for j,z in enumerate(old.roots(v)):
                    key=(i,b,tuple(z['s']))
                    if not 0<sub(z['s'])<=83 or z['choice']or z['win']or z['n']<2 or key in seen:continue
                    if not (z['draw']or z['turn']):continue
                    seen.add(key)
                    dt.append(dict(i=i,k=k,b=b,j=j,s=z['s'],entry=q['entry']))
    save('layer/index.gz',dt)
    def worker(w):
        with serve('c')as p:
            for ix in range(w,len(dt),5):
                f=f'layer/law/{ix}.gz'
                if (OUT/f).is_file():continue
                x=dt[ix];r=rows[x['i']]
                v=ask(p,r,'patch7',[*old.cfg(0,x['b']),*x['s'],1024])
                if not v.get('W7'):v['W7']=[]
                save(f,v)
    with ThreadPoolExecutor(5)as t:list(t.map(worker,range(5)))
    out=[]
    for ix,x in enumerate(dt):
        v=get(f'layer/law/{ix}.gz');t=v['W7'];w,n,c,idx,d,size,price,cost=v['Q7'][0]
        assert sum(ti[0]for ti in t)==d and len(t)==size
        out.append(dict(index=ix,i=x['i'],k=x['k'],budget=x['b'],step=x['j'],cost=c,d=d,n=size,
            hp=sub(x['s']),positive=sum(a[2]>0 for a in t),exact_zero=sum(a[2]==0 for a in t),
            linked=sum(a[3]for a in t),old=price,boundary_ms=cost/1e6))
    table('BOUNDARY.csv',out)
    for b in (24,58):
        g=[a for a in out if a['budget']==b and a['n']>=2]
        print(len(out),b,len(g),sum(a['n']for a in g),sum(a['positive']for a in g))
def choose():
    # First distinct input per engineering world and budget. Skip only large laws.
    vs=tab('BOUNDARY.csv')
    res=[];seen=set()
    for r in vs:
        i,b,n=[int(r[x])for x in ('i','budget','n')]
        if not 2<=n<=350 or (i,b)in seen:continue
        seen.add((i,b));res.append(int(r['index']))
    return res
def run():
    pins();chart=choose();rows=group('pilot');dt=get('layer/index.gz')
    opt=param(post=4100,share=15,style=15,target=1,near=69,look=3,calls=4,gate=24)
    save('layer/plan.json',dict(indices=chart,plan=opt,tag='c'))
    start=elapsed()
    import queue
    pending=queue.Queue()
    for ix in chart:pending.put(ix)
    def worker(w):
        with serve('c')as p,old.serve('v1',MODELS)as base,ref()as alt:
            while not pending.empty():
                try:ix=pending.get_nowait()
                except queue.Empty:break
                f=f'layer/dealt/{ix}.gz'
                if (OUT/f).is_file():continue
                x=dt[ix];r=rows[x['i']];b=x['b'];s=x['s'];rd=Reader(alt,r)
                v=readboundary(p,base,rd,r,s,b)
                assert v['W7']==get(f'layer/law/{ix}.gz')['W7']
                records=[]
                for w,a,t,linked,actual,k,h,*u in v['W7']:
                    y=game(p,r,0,opt,b,s=u)
                    if take(y)!=None:
                        cert=confirm(p,base,alt,r,u,opt,b,0,y['J7'][0])
                        g=cert['guarantee']
                    else:g='0';cert={}
                    records.append(dict(w=w,first=a,last=t,linked=linked,actual=actual,v=y,cert=cert,strict=g))
                save(f,dict(ix=ix,x=x,rows=records,den=v['Q7'][0][4]))
                if ix%4==0:print(ix,len(records),sum(bool(t['cert'])for t in records),elapsed()-start,watch())
    with ThreadPoolExecutor(5)as t:list(t.map(worker,range(5)))
    results()
def results():
    chart=choose();out=[]
    for ix in chart:
        z=get(f'layer/dealt/{ix}.gz')
        x=z['x'];d=z['den'];rows=z['rows'];assert d==sum(t['w']for t in rows)
        for key,order in orders(rows):
            for lim in (4,16,37,1000):
                chosen=order[:lim]
                gain=sum(F(t['w'],d)*F(t['strict'])for t in chosen)
                out.append(dict(i=x['i'],k=x['k'],base=x['b'],step=x['j'],index=ix,den=d,law=len(rows),limit=lim,
                      use=len(chosen),ranking=key,bound=str(gain),covered=sum(t['w']for t in chosen)/d,
                      first=sum(t['v']['J7'][0][2]==1 for t in chosen if t['cert']),
                      fixed=sum(t['v']['J7'][0][2]==5 for t in chosen if t['cert']),
                      strict=sum(bool(t['cert'])for t in chosen),spent_ms=sum(t['v']['wall']for t in chosen)/1e6,
                      added_ms=sum(m[-1]for t in chosen for m in t['v'].get('M7',[]))/1e6,
                      lazy_ms=sum(m[-1]*t['w']/d for t in chosen for m in t['v'].get('M7',[]))/1e6))
    table('LAYER.csv',out)
    for b in (24,58):
        g=[q for q in out if q['base']==b and q['ranking']=='mass'and q['limit']==1000]
        print(b,len(g),sum(t['law']for t in g),sum(t['strict']for t in g),sum(F(t['bound'])for t in g))
if __name__=='__main__':
    for a in sys.argv[1:]:globals()[a]()
