"""Full finite-menu enumeration. No partial graph is used as a reference."""
from methods10 import *
from analyse9 import forest,inspect
from fractions import Fraction as F
def previous(rank):
    t=next(v for v in csvread(D9/'SMALL.csv')if v['rank']==rank and v['status']=='exact')
    p=Z9/t['batch']/(t['j']+'.gz')
    assert hashfile(p)==t['hash']
    lines=load(p)['lines']
    local=inspect(lines)[0]
    assert all(str(x)==t[k]for k,x in local.items())
    v,_,a,cost,rows,_=forest(lines)
    out=[]
    for i,path in a.items():
        paid,d=cost[i]
        def price(f):
            return paid+sum((w*f([v[j]for j in m])for w,m in rows[i]),F())/d
        out.append(([int.from_bytes(bytes(path),'little'),len(path)],str(price(lambda w:w[0])),str(price(min))))
    return out
def dag(data):
    """Columns base, optimum, neural fixed, neural adaptive, true adaptive,
    and exact cost of holding the current first future choice greedy."""
    depth=data[-1][1][0]
    values=[None];ids=[];meta={}
    for typ,line in data[:-1]:
        if typ=='R':
            ids=list(line);continue
        i,*tail=line
        assert i==len(values)
        if typ=='A':
            word,size,paid,net,den,turn,draw,*edges=tail
            assert den>0 and len(edges)%2==0 and size>0
            rows=list(zip(edges[::2],edges[1::2]))
            assert all(0<j<i and w>0 for j,w in rows)and sum(w for j,w in rows)<=den
            meta[i]=[word,size,paid,net,turn,draw]
            def calc(h,k):
                return paid+sum((w*values[j][h][k]for j,w in rows),F())/den
            q0=calc(0,0);nn=paid+F(net,1000)
            row=[(q0,q0,nn,nn,q0)]
            d=min([len(values[j])-1 for j,w in rows]+[depth])
            for h in range(1,d+1):
                row.append((q0,*(calc(h,k) for k in range(1,5))))
                assert row[h][1]<=min(row[h-1][1],row[h][4])
        else:
            assert typ=='S'
            key,d,*choices=tail
            assert 1<=len(choices)<=3 and all(0<j<i for j in choices)
            row=[]
            for h in range(d+1):
                w=h-int(len(choices)>1 and h>0)
                kids=[values[j][w]for j in choices]
                if h==0:row.append(kids[0]);continue
                j=min(range(len(kids)),key=lambda j:kids[j][3])
                row.append((kids[0][0],min(x[1]for x in kids),kids[0][2],kids[j][3],kids[j][4]))
        values.append(row)
    assert ids
    return [dict(item=meta[i],vals=[[str(x)for x in col]for col in values[i]])for i in ids]
def run():
    plan=roots('plan')
    ids=plan['closed']+plan['open']
    store('small/lock.json',dict(ids=ids,binary=hashfile(EXE),diag=hashfile(OUT/'diag/lock.json'),caps=[21500,11000,6500]))
    with engine()as h:
        for k in ids:
            dest='small/'+k+'.gz'
            if (OUT/dest).exists():continue
            z=load('diag/'+k+'.gz')
            main=menu(z['B'],z['C'],z['W'])
            old=previous(k)if k in plan['closed']else []
            paths=main+[path for path,_,_ in old if path not in main]
            g,s=root(k)
            attempts=[]
            modes=[(paths,d)for d in (2,1,0)]if old else [(paths,2)]
            if old and len(paths)>len(main):modes+=[(main,2),(main,1),(main,0)]
            for pool,d in modes:
                cap=[6500,11000,21500][d] if old else 1700
                data=solve(h,'exact',g,s,[cap,3,d,len(pool),*sum(pool,[])])
                attempts.append([len(pool),*data[-1]])
                if data[-1][0]=='N':break
                if not old:break
            records=dag(data)if data[-1][0]=='N'else []
            if records:
                assert [q['item'][:2]for q in records]==pool
                for a,f,_ in old:
                    if a in pool:assert records[pool.index(a)]['vals'][0][0]==f
            store(dest,dict(old=old,paths=pool,attempts=attempts,graph=data,records=records))
            print(k,len(pool),attempts[-1][:2],data[-1][1][:3])
if __name__=='__main__':run()
