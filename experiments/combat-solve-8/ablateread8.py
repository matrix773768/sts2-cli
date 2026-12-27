
from policyread8 import *
def run(tag,label):
    preflight()
    data=read(Z/'proof/checked-rival25.gz')['rows']
    pool=read(Z/'stops/stops21.gz')['stops']
    out=[]
    with worker8(tag)as u:
        for r in data:
            v=pool[r['i']];g,root=subject(v);q,_=quote(g,root,u,'j',0)
            for k in ('live','prefix'):
                o=dict(i=r['i'],rank=r['rank'],option=k,action=r[k],competitor=r['ev'],actual=r['actual'])
                for a in ('tail','j'):
                    x=read(Z/f"ablation/{label}/{r['i']}-{k}-{a}.gz")
                    assert x['tag']==tag and x['stop']==v['id'] and x['arm']==a and x['prefix']==r[k]
                    opt=x['option']
                    if opt:
                        assert opt['path']==x['prefix']and opt in q['choices']
                        o.update(samples=opt['n'],sample=str(F(opt['total'],opt['n'])))
                    o[a+'_state']=x['status']
                    if x['status']!='complete':
                        assert 'pi'not in x
                        continue
                    price=review(u,x,dict(v,path=r[k]),override=r[k])
                    if a=='j' and k=='live':assert price==F(r['actual'])
                    assert price>=F(r['bound'])
                    o[a]=str(price)
                print(o['i'],o['option'],[round(float(F(o[t])),5)if t in o else'-'for t in ('sample','tail','j','competitor')],flush=True)
                out.append(o)
    save(f'proof/ablation-{label}.gz',dict(tag=tag,rows=out))
if __name__=='__main__':run(*sys.argv[1:])
