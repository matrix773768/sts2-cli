"""How much decision improvement can be recovered on independent columns?"""
from matrixss import *
from effects import price
from statistics import mean
def gate(data,a,b,n,step=3):
    if a==b:return a,set()
    v=data[step][0][:n]
    cells={(step,k,i) for k in range(n)for i in (a,b)}
    if any(r[a]is None or r[b]is None for r in v):return a,cells
    diff=[u(r[b])-u(r[a]) for r in v]
    d=sum(diff)/n
    se=math.sqrt(max(0.,sum(x*x for x in diff)/n-d*d)/(n-1))
    return (b if d>.18*se+.28 else a),cells
def analyze(series,mat,book,output):
    rows=[];gaps=0
    for f in sorted((OUT/'matrix'/mat).glob('*.gz')):
        p=OUT/'fixed'/series/f.name
        if not p.exists():continue
        x=read(p);v=read(f);s=x['s'];r=x['r']
        assert v['r']==r
        risk=confirm(v['table'],x)
        data=v['table']['stages']
        y=get(f'price/{book}/{f.name}')
        assert menu(x)==menu(y)
        quotes=price(y)
        if quotes is None:gaps+=1;continue
        a,b,c=risk[2]
        other=sorted(set(range(len(quotes)))-{b})
        score0=[sum(u(row[i])or 0 for row in data[0][0]) for i in range(len(quotes))]
        raw=max(other,key=lambda j:score0[j])if other else b
        names=[('base',a,b,c),('direct',a,raw,c)]
        for m,(v,w,cm)in risk.items():
            if m!=2:names.append((str(m),v,w,cm))
        for label,v,w,cm in names:
            calls=c|cm
            for n in (0,24,48,96):
                if n:
                    pick,extra=gate(data,b,w,n);charged=calls|extra
                else:pick=w;charged=cm
                ns=sum(data[stage][1][k][i][0] for stage,k,i in charged)
                steps=sum(data[stage][1][k][i][1] for stage,k,i in charged)
                rows.append(dict(key=f.stem,donor=r['donor'],cell=r['cell'],label=label,tickets=n,pre=v,choose=pick,
                        anchor=b,alt=w,changed=int(pick!=b),ncols=len(charged),ns=ns,steps=steps,
                        u=quotes[pick],du=quotes[pick]-quotes[b],d0=quotes[v]-quotes[a],
                        regret=max(quotes)-quotes[pick],potential=max(quotes[b],quotes[w])-quotes[b]))
    save('score/'+output+'.gz',orjson.dumps(dict(series=series,mat=mat,book=book,gaps=gaps,rows=rows)))
    info(output,len(rows),gaps)
    for n in [0,48]:
        for lab in ['base','direct','3','4','6','7','11','12','13','15']:
            z=[t for t in rows if t['label']==lab and t['tickets']==n]
            if z:print(n,lab,len(z),sum(q['changed']for q in z),*[round(mean(t[k]for t in z),4)for k in ('du','potential','regret','steps')])
if __name__=='__main__':analyze(*sys.argv[1:])
