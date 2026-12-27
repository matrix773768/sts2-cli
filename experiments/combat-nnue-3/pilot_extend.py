"""Single diagnostic extension, no training or model changes. Reuse only the
54 pilot choices to examine continuation noise and second-iteration headroom."""
from pilot3 import *
from concurrent.futures import ThreadPoolExecutor
def run():
    a=get('pilot/prices.gz')
    roots={v['rank']:v for v in get('pilot/plan.gz')['rows']}
    save('pilot/refine.json',dict(cases=pin(OUT/'pilot/prices.gz'),frozen=verify_weight('G2a'),
          n=192,shifts=2,fixed='same T 24 votes, no reselection on audit trajectories',group='S only'))
    def worker(k):
        out=[]
        with service(BUILD,'G1') as old,service(BUILD,'G2a') as new:
            for i in range(k,len(a),6):
                c=a[i]
                r=roots[c['rank']]
                s=c['state']
                obj=send(new,'cross',r,*s,24)
                assert not any(obj['C'][0])
                assert [x[:7]+[x[8]] for x in c['menu']]==[x[:7]+[x[8]] for x in obj['X']]
                picks=c['ix'][1:]+[min(obj['X'],key=lambda x:x[-1])[0]]
                columns=[]
                key=sha(raw([r['key'],s]))
                for tag,h,role in [('mu',old,0),('G1',old,1),('G2a',new,1)]:
                    quotes=qpair(h,r,s,role,192,key,picks,'matched-precision')
                    columns.append(quotes)
                out.append(dict(i=i,quotes=columns,picks=picks,menu=obj['X']))
        return out
    with ThreadPoolExecutor(6) as ex:z=sorted(sum(ex.map(worker,range(6)),[]),key=lambda v:v['i'])
    save('pilot/refine.gz',z)
    light=[]
    for obj in z:
        for k in range(2):
            i=obj['i'];x,y=obj['picks'][k:k+2]
            old=delta(obj['quotes'][k],x,y);new=delta(obj['quotes'][k+1],x,y)
            assert old is not None and new is not None
            light.append(dict(gen=k+2,rank=a[i]['rank'],pos=a[i]['pos'],before=x,after=y,change=int(x!=y),
                    old1=old[0],old2=old[1],new1=new[0],new2=new[1],old=mean(old),new=mean(new)))
    table('PILOT_PRECISION.csv',light)
    for k in [2,3]:
        b=[v for v in light if v['gen']==k]
        d=[v for v in b if v['change']]
        print(k,len(b),len(d),mean(v['new'] for v in b),mean(v['old'] for v in b),sum(v['new1']*v['new2']>0 for v in d))
if __name__=='__main__':run()
