
"""Cold exact repricing of two costly research players on counterexamples.
The player selects its own prefix each time. The alternative witness is only
opened by the comparison pass after all decisions have been stored."""
from policy8 import evaluate
from policyread8 import *
IDS=(283,481,511,512)
def discover(tag,label,arm,cap='24000',seconds='65'):
    preflight()
    pool=read(Z/'stops/stops21.gz')['stops']
    with worker8(tag)as u:
        for i in IDS:
            v=pool[i];g,s=subject(v)
            q,_=quote(g,s,u,arm,0)
            temp=dict(v,path=q['path'])
            x=evaluate(u,temp,arm,int(cap),float(seconds))
            x.update(arm=arm,i=i,path=q['path'],tag=tag,rank=v['rank'],id=v['id'])
            print(i,arm,x['status'],x['calls'],x.get('price'),round(x['elapsed'],2),timestamp(),flush=True)
            save(f'policytrial/{label}/{arm}-{i}.gz',x)
def verify(tag,label,arms):
    preflight()
    pool=read(Z/'stops/stops21.gz')['stops']
    references={v['i']:v for v in read(Z/'proof/checked-rival25.gz')['rows']}
    out=[]
    with worker8(tag)as u:
        for i in IDS:
            v=pool[i];r=references[i]
            for arm in arms:
                x=read(Z/f'policytrial/{label}/{arm}-{i}.gz')
                assert v['id']==x['id']and x['tag']==tag and x['arm']==arm and x['i']==i
                row=dict(i=i,arm=arm,rank=v['rank'],status=x['status'],match=x['path']==r['prefix'],calls=x['calls'])
                if x['status']=='complete':
                    price=review(u,x,dict(v,path=x['path']))
                    assert price>=F(r['bound'])
                    row.update(price=str(price),gapmax=str(price-F(r['bound'])),gapmin=str(price-F(r['ev'])))
                else:assert 'pi'not in x
                print(arm,i,row['status'],float(F(row.get('gapmax',-1))),timestamp(),flush=True)
                out.append(row)
    save(f'proof/trial-{label}.gz',dict(tag=tag,rows=out))
if __name__=='__main__':
    if sys.argv[1]=='price':discover(*sys.argv[2:])
    elif sys.argv[1]=='read':verify(*sys.argv[2:])
    else:raise ValueError
