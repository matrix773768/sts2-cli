"""Rational evaluation of the actual frozen continuation. No sampled estimates for over-limit cases."""
from attest7 import *
def frozen(base,rd,s,b,m,ceiling=2500,h=0,first=None):
    ids={};solved={};rows=[];progress=set();count=Counter()
    def encode(y):
        if y not in ids:ids[y]=len(ids)
        return ids[y]
    def dfs(y,depth):
        if won(y):return F(),0,F(),F()
        if y in solved:
            count['hits']+=1
            assert solved[y][1]+depth<=128
            return solved[y]
        if y in progress or depth>=128:raise OverflowError('cycle or long')
        if len(solved)+len(progress)>=ceiling:raise OverflowError('work')
        progress.add(y)
        q=root(base,rd.r,y,b,m);route=word(q['path'],q['l'])
        if not rows and depth==h and first!=None:assert first==route
        c,d,law=rd.segment(y,route)
        if len(law)>5000:raise OverflowError('width')
        assert c==q['c']
        count['edges']+=len(law)
        value=F(c);height=1;sq=F(c*c);potion=F(sum(x in DRINK for x in route));link=[]
        for child,k in law.items():
            f,height2,sq2,p2=dfs(child,depth+1)
            height=max(height,height2+1)
            value+=F(k,d)*f
            sq+=F(k,d)*(sq2+2*c*f)
            potion+=F(k,d)*p2
            link.append((encode(child),k))
        progress.remove(y)
        rows.append([encode(y),route,c,d,link,str(value),str(sq),str(potion)])
        solved[y]=(value,height,sq,potion)
        return solved[y]
    pos=encode(tuple(s));info=dict(cost='',variance='',potion='',reason='')
    try:
        cost,n,sq,pot=dfs(tuple(s),h)
        assert n+h<=128
        info.update(cost=str(cost),variance=str(sq-cost**2),potion=str(pot))
    except OverflowError as exc:info.update(reason=str(exc))
    return dict(ids=list(ids),rows=rows,info=info,index=pos,n=len(solved),ct=count)
def pilots():
    pins();todo=[]
    for mode in ['grid','heavy']:
        for file in sorted((OUT/'development'/mode).glob('*.gz')):
            x=get(file);plans=get(file.parent/'plan.json')['plans']
            for a,v in x['games'].items():
                if take(v)!=None and v['J7'][-1][2]in(1,5):
                    i=x['i'];k=x['k'];b,z=plans[a]
                    todo.append((mode,a,i,k,b,z,v,x['games']['B'+str(b)],x['key']))
    lockcache=sorted({(x[2],x[3],x[4],take(x[6])) for x in todo})
    def worker(w):
        with ref()as alt,old.serve('v1',MODELS)as v1,serve('b')as p,old.serve('v35p')as tr:
            for i,k,b,h in lockcache[w::4]:
                r=group('pilot')[i];rd=Reader(alt,r)
                items=[t for t in todo if (t[2],t[3],t[4],take(t[6]))==(i,k,b,h)]
                filename=f'recheck/price/{i}-{k}-{b}-{h}.gz'
                base=items[0][7];key=items[0][8];s=trace(tr,r,key,base)[h]
                if (OUT/filename).is_file():a=get(filename)
                else:
                    a=frozen(v1,rd,s,b,0,10000,h,path(base['T'][h]))
                    save(filename,a)
                print('old',i,k,b,h,a['n'],a['info'])
                for mode,name,_,_,_,z,v,bb,_ in items:
                    f=f'recheck/cert/{mode}-{i}-{k}-{name}.gz'
                    if (OUT/f).exists():continue
                    assert pair(bb,v)==h
                    ss=trace(tr,r,key,v)
                    j=v['J7'][-1];assert ss[h]==s
                    result=confirm(p,v1,alt,r,s,z,b,0,j,(v,h,ss),legacy=True)
                    if a['info']['cost']:assert F(a['info']['cost'])>=F(result['fixed_L'])
                    save(f,dict(result=result,paid=bb['B'][0][0]-v['B'][0][0],info=a['info'],h=h,base=b,arm=name,mode=mode,i=i,k=k))
                    print('inspected',i,k,b,name,result['value'],result['guarantee'])
    with ThreadPoolExecutor(4)as pool:list(pool.map(worker,range(4)))
    rows=[]
    for f in sorted((OUT/'recheck/cert').glob('*.gz')):
        v=get(f);info=v.pop('info');t=v.pop('result');ct=t.pop('counts');value=t.pop('value')
        rows.append(dict(**v,**t,old=info['cost'],new=value,delta=str(F(info['cost'])-F(value))if info['cost']else '',old_n=info['variance'],legal=ct.get('legal',0)))
    assert len(todo)==len(rows)
    table('PILOT_PRICE.csv',rows)
if __name__=='__main__':pilots()
