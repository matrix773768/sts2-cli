"""Complete diagnostic board. Read partial prefixes per the requested stage."""
from fixedss import *
from effects import u,menu,ledger
import math
def collect(tag,group,label,limit,lane,total):
    check();written=0
    with conf(),closing(Client(tag))as host:
        for i,r in enumerate(sample(group,limit)):
            if i%int(total)!=int(lane):continue
            k=f"matrix/{label}/{r['key']}.gz"
            if (OUT/k).exists():continue
            v=host.wide(query(r),book_ss=True,step_d=r['idx'])
            if 'stages'not in v:raise RuntimeError(str(v)[:300])
            b=get('base/'+r['id']+'.gz')['result']['rows'][r['at']]['s']
            assert v['menu']==[s[0]for s in b['menu']]
            for row in b['columns']:
                assert all(row[j+1]==v['stages'][row[0]][0][row[1]][row[j]]for j in range(2,len(row),2))
            save(k,orjson.dumps(dict(r=r,table=v)));written+=1
            if written in (1,5)or written%20==0:info('matrix',label,lane,r['key'],written)
def r12(data,initial,costs,terminal=False):
    cells=set()
    def run(stage,ids,n):
        z=data[stage][0]
        for k in range(n):
            for i in ids:
                cells.add((stage,k,i))
                if z[k][i]is None:return None
        ans=[]
        for i in ids:
            dx=[u(row[i])-u(row[ids[0]])for row in z[:n]]
            d=sum(dx)/n
            se=math.sqrt(max(0.,sum(x*x for x in dx)/n-d*d)/(n-1))
            prior=min(12.,max(0.,costs[i]-costs[initial]))
            ans.append(d-.13*prior-.18*se-.28)
        return ans
    order=list(range(len(costs)))
    if len(order)<2 or terminal:return initial,cells
    order[0],order[initial]=order[initial],order[0]
    score=run(0,order,24)
    if score is None:return initial,cells
    best=sorted((i for i in range(1,len(order))if score[i]>0.),key=lambda x:-score[x])[:3]
    if not best:return initial,cells
    ids=[initial]+[order[i] for i in best]
    second=run(1,ids,48)
    if second is None:return initial,cells
    j=max(range(1,len(ids)),key=lambda i:(second[i],i))
    if second[j]<=0.:return initial,cells
    last=run(2,[initial,ids[j]],64)
    return (ids[j]if last is not None and last[1]>0. else initial),cells
def confirm(table,x):
    assert table['menu']==menu(x)
    res={};s=x['s']
    for m,row in ledger(x).items():
        a,b,cost=row[1:4];z=s['menu'][a]
        j,c=r12(table['stages'],a,cost,z[5]and z[6]>0)
        assert j==b,(x['r']['key'],m,a,j,b,len(c),row[8],z[5:])
        res[m]=(a,j,c)
    return res
if __name__=='__main__':
    cmd,*a=sys.argv[1:]
    if cmd=='run':lanes(int(a[-1]),'cols',*a[:-1])
    elif cmd=='cols':collect(*a)
    else:raise ValueError(cmd)
