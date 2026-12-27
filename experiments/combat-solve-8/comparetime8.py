"""Fixed schedule replay benchmark. Validate every visited decision, probability and charge."""
from ctx8 import *
def run(old,new,arm):
    import statistics as st
    rows=[];totals=[0,0,0]
    root=Z/'paired'
    paths=sorted((root/old).glob('*.gz'),key=lambda p:int(p.stem))
    assert len(paths)==len(list((root/new).glob('*.gz')))
    fields='codes tape moves turns settled death paid law off loss bills drink discard hashes'.split()
    for p in paths:
        a=read(p);b=read(root/new/p.name)
        assert (a['key'],a['schedule'])==(b['key'],b['schedule'])
        x=a['results'][arm];y=b['results'][arm]
        for k in fields:assert x[k]==y[k],(p,k)
        assert [{k:v for k,v in q.items()if k!='ns'}for q in x['quotes']]==[{k:v for k,v in q.items()if k!='ns'}for q in y['quotes']]
        if p.stem=='0':continue
        totals=[u+v for u,v in zip(totals,y['profile'],strict=True)]
        rows.append(dict(key=a['key'],i=int(p.stem),n=len(y['codes']),loss=y['loss'],a=x['clock']['wall'],b=y['clock']['wall'],
                    cpu_a=x['clock']['cpu'],cpu_b=y['clock']['cpu'],update_a=x['split'][-1],update_b=y['split'][-1],profile=y['profile']))
    sums={k:sum(v[k]for v in rows)for k in rows[0]if k not in ('key','profile')}
    print(sums,totals,round(st.median(r['a']/r['b']for r in rows),3))
    save(f'study/time-{old}-{new}.json',dict(sums=sums,totals=totals,rows=rows))
if __name__=='__main__':run(*sys.argv[1:])
