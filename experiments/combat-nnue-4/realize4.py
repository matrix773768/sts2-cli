"""Exploratory policy hand-off on tune only. Use the independent reader.
Blocks select a committed teacher action on one shift and charge it on the other."""
from quality4 import *
from stats4 import ci
from series4 import *
def run():
    guard()
    cfg=design()
    ms,vs,(_,dev),src=data()
    refs=references(ms,dev)
    memo=get('review/tune.gz')
    arms=['G1','B8a','Randa','Focusa','Samea']
    result=[];rolls=[]
    for mid,ref in refs.items():
        m=ms[mid]
        assert m['split']==1
        picks={a:int(np.argmin(memo[a][str(mid)])) for a in arms}
        for col in [1,2]:
            ids=dict(**picks,S=int(ref['r'+str(col)].argmin()),O=int(ref['o'+str(col)].argmin()))
            rolls.append((mid,3-col,ids))
    def part(k):
        ledger=[]
        with ExitStack() as stack:
            hosts={a:stack.enter_context(service('reader',a)) for a in arms}
            for mid,b,idx in rolls[k::6]:
                ref=refs[mid];m=ms[mid];i=m['i'];j=m['j']
                _,visit,path=vs[i]
                mask=sum(1<<u for u in set(idx.values()))
                args=[v for step,p in enumerate(path[:j+1]) for v in (p,number('ref'+str(b),mid),mask if step==j else 0,32)]
                prices={'Q2':{a:ref['r'+str(b)][ix] for a,ix in idx.items()}}
                cuts={}
                for a,h in hosts.items():
                    data=send(h,'reprice',src[i],visit,j+1,0,0,12,0,0,0,*args)
                    y={}
                    for step,ix,word,length,fee,price,*votes in data['Q']:
                        assert step==j and m['f'][ix][1:]==[word,length,fee]
                        assert abs(price/1000-memo[a][str(mid)][ix])<1e-9
                        if -1 in votes:cuts[a]=cuts.get(a,0)+votes.count(-1)
                        y[ix]=fee+(float(np.mean(votes)) if votes else 0)
                    prices[a]={key:y[ix] for key,ix in idx.items()}
                assert all(prices['G1'][key]==ref['o'+str(b)][ix] for key,ix in idx.items())
                ledger.append(dict(mid=mid,enc=src[i]['enc'],world=src[i]['master'],block=b,idx=idx,prices=prices,cuts=cuts))
        return ledger
    with ThreadPoolExecutor(6) as pool:
        for v in pool.map(part,range(6)):result+=v
    save('review/realize.gz',result)
    valid=[r for r in result if not r['cuts']]
    report=[]
    for first,second in [('O','S'),('G1','Focusa'),('B8a','Focusa'),('Randa','Focusa'),('Samea','Focusa')]:
        for tail in ['Q2',*arms]:
            delta=defaultdict(list);unit=[];change=0
            for r in valid:
                p=r['prices'][tail]
                same=r['idx'][first]==r['idx'][second]
                change+=int(not same)
                x=p[first]-p[second]
                unit.append(x)
                delta[r['world']].append(x)
            byworld=[np.mean(a) for _,a in sorted(delta.items())]
            lo,hi=ci(byworld)
            report.append(dict(base=first,test=second,tail=tail,blocks=len(valid),omitted=len(result)-len(valid),changes=change,
                               saved=np.mean(unit),changed_mean=sum(unit)/change if change else None,
                               world_mean=np.mean(byworld),lo=lo,hi=hi))
    table('HANDOFF.csv',report)
    print(len(valid),len(result),[(x['tail'],round(x['saved'],4)) for x in report[:6]])
if __name__=='__main__':run()
