"""Exploratory horizon audit. Keep the original boundary-relative panel.
Charge the same four future hands after the current turn has actually ended."""
from lab8 import *
import transplant8 as t,inspect
def main():
    import price8
    verify('RETURN')
    src=inspect.getsource(t.price)
    src=src.replace("elif mode=='two':p=w.sea(t+4)", "elif mode in ('two','oldtail','four'):p=w.sea(z+5)")
    src=src.replace('due,4)','due,5-change)')
    src=src.replace("if mode=='exact'else .16", "if mode in ('exact','oldtail')else .16")
    src=src.replace("if mode=='exact'else 0,samples=0 if mode=='exact'else 2",
        "if mode in ('exact','oldtail')else 0,samples=0 if mode in ('exact','oldtail','four')else 2")
    assert src.count('oldtail')==4 and '5-change'in src and 'z+5'in src
    ns=dict(vars(t));exec(src,ns)
    all0=[]
    source=rows(D/'FACTORS.csv')
    for a in t.CELLS8:
        saved=get(W/f'return/{a}.gz')
        dst=W/f'aligned/{a}.gz'
        if dst.exists():all0.extend(get(dst)['out']);continue
        prev={int(x['j']):x for x in source if int(x['a'])==a}
        panel={x[0]:x for x in t.load(a)if x[0]in prev}
        data=[panel[r['j']]for r in saved['rows']]
        values={m:ns['price'](a,data,m)for m in ['oldtail','four','two','stress']}
        out=[]
        for r,q in zip(saved['rows'],data,strict=True):
            words=q[3];true=q[-1];i=len(out)
            r['reveal']=int(any((w%16)in (11,12,13) for w in words))
            for k,v in values.items():
                pos=next(j for j,x in enumerate(v[i])if x<min(v[i])+1e-8)
                r[k]=float(true[words[pos]]);r[k+'Ix']=pos
                if not r['reveal']:assert pos==int(prev[r['j']][k+'Ix'])
            out.append(r)
        log(dst,dict(values=values,out=out));all0.extend(out)
        tick('aligned');print(a,flush=True)
    table('ALIGNED',all0)
    for group in ['open','late','one','all']:
        entries=[r for r in all0 if group in ('all',r['phase'])]
        print(group,len(entries),sum(r['reveal']for r in entries),[round(st.mean(r[m]for r in entries),6)for m in ('exact','oldtail','four','two','stress')])
if __name__=='__main__':main()
