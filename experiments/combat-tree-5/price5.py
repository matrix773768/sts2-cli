"""Conditional price the real frozen search. No execution ticket or realized suffix as a continuation."""
from witness5 import *
from series5 import lock
class Budget(Exception):pass
def label(v):
    _,l,h,*_=v['O'][0]
    return F(l,Q),None if h==INF else F(h,Q)
def case(p,base,tr,drv,pos,name,j=None,capacity=260,detail=False):
    r=group('test')[pos//4];a=Reader(drv,r)
    played=get(f'math/{pos}.gz');arm=name if name in CONF else 'E'
    v=played['games'][arm+'-B']
    if j==None:j=first(v,4 if name=='early'else 2)
    s=tuple(replay(tr,r,played['ticket'],v)[j])
    start=elapsed()
    graph={};quotes={};stops={};keys={};limits=[];arb={}
    def index(k):
        if k not in keys:keys[k]=len(keys)
        return keys[k]
    def menu(k):
        u=old.roots(old.play(base,r,0,*CONF[arm],flags=9,state=k))[0]
        assert tuple(u['s'])==k
        return u
    root=menu(s)
    assert [root['path'],root['l']]==v['T'][j][1:3]
    def tree(k,stack):
        if won(k):return F(0)
        if k in stack or len(stack)>=24:raise Budget('loop/depth')
        if k in graph:return graph[k][0]
        if len(graph)>=capacity:raise Budget('states')
        m=root if k==s else menu(k)
        route=list(m['path'].to_bytes(m['l'],'little'))
        c,d,law=a.segment(k,route)
        assert c==m['c']
        if len(law)>capacity*2:raise Budget('fanout')
        total=F(c);links=[]
        for u,w in law.items():
            q=tree(u,stack+(k,))
            total+=F(w,d)*q
            links.append([index(u),w])
        graph[k]=(total,dict(k=index(k),c=c,d=d,path=route,action=m['idx'],n=m['n'],links=links,value=str(total)))
        return total
    def opt(k,lev):
        if won(k):return F(0),F(0)
        if k in quotes and (quotes[k][0]==quotes[k][1]or stops[k]>=lev):return quotes[k]
        if len(quotes)>850:raise Budget('optimal children')
        v=band(p,r,k,lev)
        stops[k]=lev;quotes[k]=label(v)
        arb[k]=v['O'][0]
        return quotes[k]
    def assess(i,level):
        x=root['a'][i]
        route=list(x[19].to_bytes(x[20],'little'))
        c,d,law=a.segment(s,route)
        assert len(law)>0 and d==sum(law.values())
        l=h=F(c)
        try:
            for u,w in law.items():
                lo,hi=opt(u,level)
                l+=F(w,d)*lo
                h=None if h is None or hi is None else h+F(w,d)*hi
        except Budget:
            limits.append('children')
            h=None
        return dict(i=i,path=route,c=c,d=d,n=len(law),lo=str(l),hi=''if h==None else str(h),
                    observed=i==root['idx'],links=[[index(u),w]for u,w in law.items()])
    lo,hi=opt(s,6)
    best=hi if hi==lo else None
    try:vb=tree(s,())
    except Budget as err:limits.append(str(err));vb=None
    b=root['idx']
    opts=[assess(b,3)]
    if detail or (best!=None and vb!=None and vb>best):
        for i in range(root['n']):
            if i!=b:opts.append(assess(i,2))
    qb=low=min1=None
    if opts[0]['lo']==opts[0]['hi']:qb=F(opts[0]['lo'])
    if best!=None and vb==best:qb=best
    if best!=None and qb==best:min1=best
    if best!=None and any(o['hi']==str(best)for o in opts):min1=best
    if len(opts)==root['n']:
        low=min(F(o['lo'])for o in opts);top=min((F(o['hi'])for o in opts if o['hi']),default=None)
        if low==top:min1=low
    if vb!=None:assert lo<=vb
    if qb!=None:assert lo<=qb and (vb==None or qb<=vb)
    loss=None
    if None not in (best,qb,min1,vb):
        loss=[min1-best,qb-min1,vb-qb];assert min(loss)>=0 and sum(loss)==vb-best
    def text(q):return ''if q==None else str(q)
    summary=dict(pos=pos,arm=name,j=j,enc=r['enc'],l=text(lo),h=text(hi),base=text(vb),picked=text(qb),minimum=text(min1),
        omitted=text(loss[0])if loss else '',choice=text(loss[1])if loss else '',later=text(loss[2])if loss else '',
        n=root['n'],priced=len(opts),exact=sum(u['lo']==u['hi']for u in opts),base_nodes=len(graph),states=len(quotes),limit=','.join(set(limits)))
    for k in arb:index(k)
    return dict(summary=summary,idx=index(s),root=root,opts=opts,tree=[q for v,q in graph.values()],
        opt=[[index(k),stops[k],*x]for k,x in arb.items()],states=list(keys),seconds=elapsed()-start)
def run(plan):
    lock()
    with serve()as p,old.serve('v1',MODELS)as base,old.serve('v35p')as tr,ref()as drv:
        for row in plan:
            pos,arm,j,cap,det=row;f=f'prices/{arm}-{pos}-{j}.gz'
            if (OUT/f).exists():continue
            y=case(p,base,tr,drv,*row)
            print(y['summary'],round(y['seconds'],2))
            save(f,y)
def small():
    run([(478,'Y',3,300,True),(45,'E',None,150,True),(72,'E',None,100,True),(194,'E',None,240,True),
         (196,'E',None,240,True),(16,'early',None,240,True),(138,'E',None,120,False),
         (173,'E',None,120,False),(69,'E',None,220,False),(166,'E',None,370,False),(305,'J51',None,200,False)])
def gather():
    rows=[get(f)['summary']for f in sorted((OUT/'prices').glob('*.gz'))]
    print(Counter((r['limit'],r['choice'])for r in rows))
    table('DECOMPOSE.csv',rows)
if __name__=='__main__':
    for k in sys.argv[1:]:globals()[k]()
