"""Paired conditional reruns. One mean per decision, inference by donor."""
from strongss import results,OUT,get,info,save,digest,orjson,Counter,read
from statistics import mean
import sys,math
def utility(x):return x+48*(x>0)
def rows_for(data,weight=None):
    rows=[]
    for q in data:
        design=q['details']
        for name,(index,_)in design['items'].items():
            anchor=next(iter(design['items'].values()))[0]
            slot=design['ids'].index(index)
            row={k:v for k,v in q.items()if k not in ('details','raw')}
            row.update(name=name,original=anchor,new=index,diff=int(anchor!=index))
            if q['bad']:
                rows.append(row);continue
            a=[x[0]for x in q['raw']]
            b=[x[slot]for x in q['raw']]
            d=[utility(y)-utility(x)for x,y in zip(a,b)]
            direct=[y-x for x,y in zip(a,b)]
            sd=(sum((x-mean(d))**2 for x in d)/(len(d)-1))**.5 if len(d)>1 else 0.
            row.update(baseU=mean(utility(x)for x in a),testU=mean(utility(x)for x in b),
                newHP=mean(b),oldHP=mean(a),delta=mean(d),hp=mean(direct),se=sd/math.sqrt(len(d)),
                rescue=sum(x==0<y for x,y in zip(a,b)),lose=sum(y==0<x for x,y in zip(a,b)))
            if weight:
                p=read(OUT/'price'/weight/(q['key']+'.gz'))
                vals=p['trace']['book'][2]
                if not any(None in v for v in vals):
                    row['cheap']=mean(utility(t[index])-utility(t[anchor])for t in vals)
            rows.append(row)
    return rows
def describe(data,weight=None):
    z=rows_for(data,weight)
    print('conditional',len(data),sum(q['bad']for q in data),len(set(q['donor']for q in data)))
    for m in sorted({r['name']for r in z}):
        t=[r for r in z if r['name']==m and r['diff']and not r['bad']]
        if not t:continue
        print(m,len(t),round(mean(r['delta']for r in t),4),round(mean(r['hp']for r in t),4),
            Counter(1 if q['delta']>0 else -1 if q['delta']<0 else 0 for q in t),
            sum(q['rescue']for q in t),sum(q['lose']for q in t))
        if weight:
            print('cheap',round(mean(r['cheap']for r in t if 'cheap'in r),4),
              'opposed',sum(r['cheap']*r['delta']<0 for r in t if 'cheap'in r))
        print('largest',[(s['key'],round(s['delta'],2),round(s.get('cheap',0),2),round(s['se'],2))for s in sorted(t,key=lambda t:-abs(t['delta']))[:4]])
    return z
if __name__=='__main__':
    version,n,prices=sys.argv[1:]
    data=results(version,n)
    z=describe(data,prices)
    info(save(f'score/strong-{version}-{n}.gz',orjson.dumps(dict(n=int(n),source=digest(OUT/'cont'/version/'plan.json'),rows=z))))
