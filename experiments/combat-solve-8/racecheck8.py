"""Offline same-decision audit. Full and adaptive share every sampled trial until stopping."""
from roll8 import *
import statistics
def audit(g,s,u,args):
    fields=iter(map(int,u.call(g,'dispatch',s,*args,1)))
    head=decode({k:next(fields)for k in FIELDS})
    head['distinct']=next(fields);choices=[]
    for _ in range(head['roots']):
        r=decode({k:next(fields)for k in OPTIONS})
        d,w,k=[next(fields)for _ in range(3)]
        prices=[next(fields)for _ in range(r['n'])]
        assert 0<=k<=w<=d and d>0 and sum(prices)==r['total'] and sum(x*x for x in prices)==r['squares']
        choices.append(dict(r,den=d,seen=w,atoms=k,samples=prices))
    assert next(fields,None)is None
    return dict(head,choices=choices)
def compare(a,b):
    for k in ['roots','rnode','redge']:assert a[k]==b[k]
    for u,v in zip(a['choices'],b['choices'],strict=True):
        for k in ['path','cost','score','used','den']:assert u[k]==v[k]
        assert v['samples']==u['samples'][:v['n']] and v['seen']<=u['seen']
    best=a['choices'][a['best']];pick=b['choices'][b['best']]
    copy=a['choices'][b['best']]
    return dict(a=a,b=b,changed=a['best']!=b['best'],delta=(copy['total']-best['total'])/max(1,best['n']),
                lost=(copy['seen']-pick['seen'])/copy['den'])
def summary(out):
    print('quotes',len(out),'changes',sum(t['changed']for t in out),'contested',sum(t['a']['roots']>1 for t in out))
    for k in ['a','b']:
        print(k,{m:sum(t[k][m]for t in out)for m in ['distinct','nodes','edges','trials','open','dead','closed']})
        v=[t[k]['choices'][t[k]['best']]for t in out if t[k]['roots']>1]
        print('mean missing',statistics.mean(1-z['seen']/z['den']for z in v),'all seen',sum(z['seen']==z['den']for z in v),'dist',Counter(z['n']for z in v))
    print('missed',sum(t['delta']for t in out),max((t['delta'],t['j'],t['q'])for t in out))
def run(tag,source,schedule,arm='H',limit='0'):
    bind8();v,pool,entries=inputs(schedule)
    args=BUDGET[arm];assert len(args)==4
    p=Life();out=[]
    try:
        with worker8(tag)as u:
            for j,r in enumerate(pool):
                if j==0 or int(limit)and j>int(limit):continue
                x=entries[r['entry']]
                file=read(Z/f'paired/{source}/{j}.gz')
                ref=file['results'][arm];assert file['key']==key(r)
                f=open_live(p,x['request']);g=Game8(f);s=g.init;step=0
                for k,q in enumerate(ref['quotes']):
                    a=audit(g,s,u,(*args,0));b=audit(g,s,u,(*args,1))
                    for name in FIELDS[2:]+['path']:assert a[name]==q[name],(name,j,k)
                    out.append(dict(compare(a,b),j=j,q=k))
                    for c in q['path']:
                        i=ref['tape'][step];assert ref['codes'][step]==c
                        nf,=p(actions=[i]);s,cost,w,d=advance(g,s,c,u,f['board']['hp'],nf,[0]*3)
                        assert cost==ref['bills'][step]and [w,d]==ref['law'][step]
                        f=nf;step+=1
                assert s is None
                if j%10==0:print(j,len(out),timestamp(),flush=True)
    finally:p.close()
    summary(out)
    save(f'study/race-{tag}-{source}-{arm}-{limit}.gz',dict(tag=tag,source=source,arm=arm,records=out))
if __name__=='__main__':run(*sys.argv[1:])
