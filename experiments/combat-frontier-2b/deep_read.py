"""Development precision experiment. Use the repair only for a labelled sensitivity.
For the test on the final independent 24 columns, bound any choice on the affected root.
"""
from scope_read import *
import learn,policy_check,pulse_review,contextlib,io
def diagnose(name):
    if name!='recheck/deep/w1412Boss-0-1.gz':return data(name)
    assert not (OUT/name).exists()
    sub=name[8:];x=data('diagnostic/'+sub);v=data('partial/'+sub)
    assert x['ticket']==v['ticket']and v['missing']==[7]and v['failure']==digest(OUT/'fail'/sub)
    assert x['tag']=='gcut'and v['exe']==binary('reval')
    for i,t in enumerate(v['runs']):
        if not t:assert i==7;continue
        assert all(x['runs'][i][k]==t[k]for k in ('tape','fees','paid','settled','drink','won'))
    return x
def patched():
    return bind(learn.block,recv=bind(recv,data=diagnose))
def guard_save(p,r):
    assert p.parent==DOC
    save(DOC/('SENS-'+p.name),r)
def bounds():
    a=data('recheck/early.gz');b=data('recheck/deep.gz')
    assert len(list((OUT/'fail/deep').glob('*.gz')))==1
    assert len(list((OUT/'recheck/deep').glob('*.gz')))==3383
    test={};all_rows=[];scores=collections.defaultdict(list)
    for j,g in enumerate(a['cases']):
        z=learn.block('early',a,j)
        v=patched()('deep',b,j)
        h=np.vstack([z,v]);assert len(h)==96
        if j==16:
            w=data('partial/deep/w1412Boss-0-1.gz')
            assert w['max_hp']==80 and g['j']==16
            test={'hp':learn.hp(h[-24:]).mean(axis=0),'win':learn.hp(h[-24:]>0).mean(axis=0)}
        for n in (4,8,12,24,48,72):
            for m,k in learn.trials(h[:n],h[-24:]):
                d=learn.record(g,k,h[-24:])
                scores[n,m].append(d)
        for n,e in [(24,72),(72,24),(48,48)]:
            for side in (0,1):
                left,right=(h[:n],h[n:])if side==0 else(h[-n:],h[:-n])
                for m,k in learn.trials(left,right):
                    q=learn.record(g,k,right)
                    all_rows.append(dict(n=n,e=e,j=j,side=side,method=m,value=q['delta'],net=q['net'],action=q['chosen']))
    out=[]
    for(n,m),u in scores.items():
        row=learn.summary(u,dict(train=n,method=m))
        for k,name in [('hp','delta'),('win','net')]:
            val=row[k]
            if n>24 and m not in ('same_hp','same_util','T'):
                bound=(test[k]-u[16][name])/47+val
                row[k+'_lower']=min(bound);row[k+'_upper']=max(bound)
            else:row[k+'_lower']=row[k+'_upper']=val
        out.append(row)
        if m in ('hp','guard','same_hp')and n>=24:
            print(n,m,*[round(row[k],4)for k in ('hp','hp_l','hp_h','hp_lower','hp_upper')])
    save(DOC/'DEEP-HELDOUT.csv',out)
    save(DOC/'SENS-DEEP-SPLITS.csv',all_rows)
    out=[]
    for n in (24,48,72):
        for m in dict.fromkeys(r['method']for r in all_rows):
            z=[r for r in all_rows if r['n']==n and r['method']==m]
            g=[r for r in z if r['j']!=16]
            assert len(g)==92
            out.append(dict(n=n,method=m,forward=mean(r['value']for r in z if r['side']==0),
                reverse=mean(r['value']for r in z if r['side']==1),both=mean(r['value']for r in z),
                excluding=mean(r['value']for r in g),win=mean(r['net']for r in z)))
    save(DOC/'SENS-DEEP-CROSS.csv',out)
def main():
    bounds()
    for fn,args in [(learn.compare,[True]),(pulse_review.main,['deep']),(pulse_review.main,['deep',True]),(policy_check.probe,['deep'])]:
        with contextlib.redirect_stdout(io.StringIO()):bind(fn,block=patched(),save=guard_save)(*args)
        print(fn.__module__,args,flush=True)
if __name__=='__main__':main()
