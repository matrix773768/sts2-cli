
"""Off-policy counterfactuals. Intervene ONLY at the first disclosed prefix.
Both players then recompute on the same rules and every positive outcome."""
from policy8 import evaluate
from policyread8 import *
def run(tag,label,count='6000',seconds='10'):
    preflight()
    data=read(Z/'proof/checked-rival25.gz')['rows']
    stops=read(Z/'stops/stops21.gz')['stops']
    start=NS()
    with worker8(tag)as u:
        for x in data:
            i=x['i'];v=stops[i];assert x['rank']==v['rank']
            g,root=subject(v)
            q,_=quote(g,root,u,'j',0)
            assert v['path']==q['path']==x['live']
            for key in ('live','prefix'):
                path=x[key]
                options=[z for z in q['choices']if z['path']==path]
                opt=options[0]if options else None
                for arm in ('tail','j'):
                    w=dict(v,path=path)
                    r=evaluate(u,w,arm,int(count),float(seconds),override=path)
                    if r['status']=='complete'and key=='live'and arm=='j':assert r['price']==x['actual']
                    r.update(i=i,tag=tag,arm=arm,prefix=path,stop=v['id'],case=key,option=opt)
                    save(f'ablation/{label}/{i}-{key}-{arm}.gz',r)
                    print(i,key,arm,r['status'],r['calls'],float(F(r.get('price',-1))),round(r['elapsed'],3),timestamp(),flush=True)
    print('elapsed',(NS()-start)*1e-9)
if __name__=='__main__':run(*sys.argv[1:])
