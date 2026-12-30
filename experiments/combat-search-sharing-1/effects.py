"""Observed utility only. H operations and terminal utility have separate units."""
from envss import *
import itertools,statistics
from statistics import mean
def ledger(x):
    return {v[0]:v for v in x['s']['ss']}
def menu(x):return [v[0]for v in x['s']['menu']]
def u(x):
    if x is None:return None
    return x+48 if x>0 else 0
def price(y):
    raw=y['trace']['book'][2]
    if any(x is None for row in raw for x in row):return None
    return [mean(u(x) for x in col)for col in zip(*raw)]
def fixed_summary(series,book,base=2):
    rows=[];gaps=0
    for f in sorted((OUT/'fixed'/series).glob('*.gz')):
        x=read(f);v=ledger(x);r=x['r']
        p=OUT/'price'/book/f.name
        if book!='-'and not p.exists():continue
        y=read(p)if book!='-'else None
        if y:
            assert menu(y)==menu(x)
            quotes=price(y)
            if quotes is None:gaps+=1;continue
        else:quotes=[0.]*len(menu(x))
        if series in ('ef','tf')and y:
            assert y['s']['menu']==x['s']['menu'] and y['s']['columns']==x['s']['columns']
        for mode,z in v.items():
            a,b=v[base][1:3];c,d=z[1:3]
            k=len(quotes)
            absolute=sum(abs(e-f)for e,f in zip(z[3],v[base][3]))/k
            shift=sum(abs(z[3][i]-z[3][j]-v[base][3][i]+v[base][3][j]) for i in range(k)for j in range(i))/max(1,k*(k-1)//2)
            rows.append(dict(mode=mode,key=f.stem,donor=r['donor'],cell=r['cell'],kind='long'if r['cell'].endswith('Boss')else'short',
                pre=c,post=d,old=a,oldpost=b,change=int(c!=a),change12=int(d!=b),
                fix=int(a!=c and d==b),new=int(a==c and d!=b),local=int(c!=d),
                error=absolute,pair=shift,preU=quotes[c]-quotes[a],postU=quotes[d]-quotes[b],
                oldU=quotes[a],nowU=quotes[d],potential=max(quotes)-quotes[d],ns=z[7],**{'c'+str(i):t for i,t in enumerate(z[4])},
                **{'m'+str(i):t for i,t in enumerate(z[6])}))
    return rows,gaps
def show(series,book='-',base='2'):
    rows,gaps=fixed_summary(series,book,int(base))
    keys=sorted(set(v['mode']for v in rows))
    if not keys:print('no records');return
    print('n',len(rows)//len(keys),gaps)
    for m in keys:
        rr=[v for v in rows if v['mode']==m]
        vals=[sum(v[k]for v in rr)for k in ('change','change12','new')]
        def stats(k):
            a=[v[k]for v in rr]
            return (round(mean(a),3),sum(x>.001 for x in a),sum(x<-.001 for x in a))
        print(m,*vals,round(mean(v['pair']for v in rr),3),stats('preU'),stats('postU'),round(mean(v['c6']for v in rr),2))
    r=[v for v in rows if v['mode']==4]
    print('coverage',[(k,round(mean(v[k]for v in r),4))for k in ('c0','c1','c2','c3','c4','c5','m0','m2','m3','m4','m5','m7','m8','m9','m10','m11','m12')])
if __name__=='__main__':show(*sys.argv[1:])
