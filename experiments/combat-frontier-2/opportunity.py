"""Counterfactual promises, at a common source under all inexpensive continuations."""
from recheck import *
styles=['split','pooled','even','fixed']
def register():
    guard(True)
    cases=[];used=set();total=0
    for j,r in enumerate(select(47)):
        ref=get('dev/anchor/T-'+r['id']+'.gz')['result']
        source={m:get('dev/long/'+m+'-'+r['id']+'.gz')['result']for m in styles}
        count=0
        for off,*_,a in ref['log']:
            ys={m:point(v,off)for m,v in source.items()}
            assert all(strip(v)==a for v in ys.values())
            if not any('resource'in v for v in ys.values()):continue
            total+=1
            props={k:v['resource']for k,v in ys.items()}
            if any(v['status']=='short'for v in props.values()):
                assert all(v['status']=='short'for v in props.values());continue
            count+=1
            promises={k:v for k,v in props.items()if v['status'] in ('changed','test')}
            if not promises:continue
            anchor=a['options'][a['best']][0]
            label=r['id']+'-'+str(off)
            g=dict(name=label,j=j,r=r,at=off,prior=a,prefix=ref['tape'][:off],paths=[anchor],methods={},meta={},index=count)
            assert label not in used
            used.add(label)
            for m,v in promises.items():
                path=a['options'][v['challenger']][0]
                assert path!=anchor
                if path not in g['paths']:g['paths'].append(path)
                g['methods'][m]=g['paths'].index(path);g['meta'][m]=v
            cases.append(g)
            if any(v['status']=='changed'for v in props.values()):break
    n=32
    ids=[ticket('opport',g,k)for g in cases for k in range(n)]
    assert len(ids)==len(set(ids))
    record=dict(when=now(),label='opport',exe=binary('reval'),tag='reval',n=n,cases=cases,total=total,
            tickets=hashlib.sha256(orjson.dumps(ids)).hexdigest(),modes=styles)
    sha=save_native('recheck/opport.gz',record)
    print(total,len(cases),sum(len(g['paths'])for g in cases),n,sha,flush=True)
if __name__=='__main__':register()
