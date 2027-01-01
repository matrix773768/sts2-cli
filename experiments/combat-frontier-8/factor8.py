"""Same 192 questions, add one-factor-at-a-time intermediate levels."""
from lab8 import *
import inspect,transplant8 as t
def main():
    import price8
    verify('RETURN');verify('M_LOCK')
    src=inspect.getsource(t.price)
    # Keep exact pressure. At 4 hands, change the terminal price separately.
    src=src.replace("elif mode=='two':", "elif mode in ('two','oldtail','four'):")
    src=src.replace("if mode=='exact'else .16", "if mode in ('exact','oldtail')else .16")
    src=src.replace("if mode=='exact'else 0,samples=0 if mode=='exact'else 2",
        "if mode in ('exact','oldtail')else 0,samples=0 if mode in ('exact','oldtail','four')else 2")
    assert src.count('oldtail')==4
    ns=dict(vars(t));exec(src,ns);price=ns['price']
    all0=[]
    for a in t.CELLS8:
        saved=get(W/f'return/{a}.gz')
        dst=W/f'factors/{a}.gz'
        if dst.exists():all0.extend(get(dst)['out']);continue
        members={r['j']for r in saved['rows']}
        panel={x[0]:x for x in t.load(a)if x[0]in members}
        data=[panel[r['j']]for r in saved['rows']]
        values={m:price(a,data,m)for m in ['oldtail','four']}
        out=[]
        for i,(r,q)in enumerate(zip(saved['rows'],data,strict=True)):
            words=q[3];true=q[-1]
            for k,v in values.items():
                pos=next(j for j,x in enumerate(v[i])if x<min(v[i])+1e-8)
                r[k]=float(true[words[pos]]);r[k+'Ix']=pos
            out.append(r)
        log(dst,dict(values=values,out=out));all0.extend(out)
        tick('factor');print(a,flush=True)
    table('FACTORS',all0)
    items=[]
    for group in ['open','late','one','all']:
        entries=[r for r in all0 if group in ('all',r['phase'])]
        scores={m:st.mean(r[m]for r in entries)for m in ('T','refresh','split','exact','oldtail','four','two','stress','menu')}
        items.append(dict(group=group,n=len(entries),**scores));print(group,[round(v,5)for v in scores.values()])
    table('MOVEMENT',items)
if __name__=='__main__':main()
