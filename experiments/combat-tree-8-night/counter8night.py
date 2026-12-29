"""Post-evaluation continuation on fresh conditional draws. Never replace a physical result."""
from blind8 import *
import fork8
def roles(c,a):
    return 'T'if a=='U'and c not in ('1Normal','1Weak')else a
def refetch(item,a):
    path=arm_file(item,roles(item['cell'],a))
    if not (OUT/path).exists():return
    x=get(path)
    assert x['slot']==item['slot']and x['donor']==item['donor']and x['arm']==roles(item['cell'],a)
    if x['status']=='FULL':return x['result']
def pair_ledger(a,b,max_per,reserve):
    f=locked();assert [a,b]in (f['review']['main'],f['review']['secondary'])
    assert max_per in f['review']['per_cell'] and reserve>=3750
    items=entries();v=f['cells']['1Normal']['config']
    changes=[];different=0;total=0;count=Counter();aggregate=Counter()
    for item in items:
        c=item['cell']
        u,x=[refetch(item,k)for k in (a,b)]
        if not u or not x:continue
        assert 'rows'in u and 'rows'in x
        total+=1
        different+=u['tape']!=x['tape']
        root=fork8.pivot(u,x)
        count[c]+=1
        if not root:continue
        aggregate[c]+=1
        changes.append(dict(cell=c,k=item['slot'],slotid=item['id'],enc=u['entry']['enc'][0],donor=item['donor'],
                     change=x['settled']-u['settled'],won=[u['won'],x['won']],paid=[u['paid'],x['paid']],**root))
    chosen=fork8.choose(changes,a,b,max_per,'blind-tree8/'+a+b)
    assert chosen and all(r['pick']in ('hash','gain','loss')for r in chosen)
    info('pool',a,b,total,different,len(changes),len(chosen),aggregate,Counter(v['cell']for v in chosen if v['pick']=='hash'))
    bundle=restore1.load_locked(PIN)
    with closing(Verify())as auth:
        for d in chosen:
            r=restoration(auth,bundle,items[d['k']])
            d['req']=hdr(r['prefix'])
    details=dict(freeze=digest(OUT/'freeze.json'),per_cell=max_per,review_reserve=reserve,n=total,different=different,common=len(changes),
                 baseline=v[a],counter=v[b],names=[a,b],counts=count,pivots=aggregate)
    return details,chosen
def start(label,a,b,maximum,trials,workers,reserve):
    f=locked()
    assert trials in f['review']['trials']
    if not (OUT/'reprices'/label/'plan.json').exists():
        details,rows=pair_ledger(a,b,maximum,reserve)
    else:
        plan=get(f'reprices/{label}/plan.json')
        details=plan['details'];rows=plan['rows']
        assert details['names']==[a,b]and details['per_cell']==maximum and details['review_reserve']==reserve and details['freeze']==digest(OUT/'freeze.json')
    fork8.run(label,f['tag'],details,rows,trials,workers,'frozen')
if __name__=='__main__':start(*sys.argv[1:4],*map(int,sys.argv[4:]))
