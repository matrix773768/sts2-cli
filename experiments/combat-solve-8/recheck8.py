
"""Final build cross-check of decisions, prices and supporting lower bounds.
For strict claims the earlier executable graph must be reproduced literally."""
from policyread8 import *
from floor8 import below
from rivalread8 import value as rival_price
def recheck(tag,suffix):
    bind8(); preflight()
    stops=read(Z/'stops/stops21.gz')['stops']
    proof=read(Z/'proof/valid23.gz')
    earlier={z['i']:z for label in ('floor22','floor23')for z in read(Z/f'proof/{label}.gz')['rows']}
    bases=[{v['idx']:v for v in read(Z/f'bounds/check21{c}.gz')['data']} for c in 'abc']
    higher={z['i']:z for label in ('tight24','tight24b')for z in read(Z/f'proof/{label}.gz')['rows']}
    rivals={z['i']:z for z in read(Z/'proof/rival25.gz')['rows']}
    verified={v['i']:v for v in read(Z/'proof/checked-rival25.gz')['rows']}
    assert set(rivals)==set(verified)
    live={};graphs={}
    for lane in proof['inputs']:
        for path in (Z/'policy'/lane).glob('*.gz'):
            for v in read(path):
                if v['status']=='complete':
                    assert v['idx']not in graphs
                    graphs[v['idx']]=v
    assert set(graphs)==set(earlier)
    final={r['rank']:r for r in read(Z/f'scan/{suffix}.gz')['rows']}
    out=[];at=NS();tally=Counter();xsec=0
    with worker8(tag)as u:
        for r,v in zip(proof['results'],stops,strict=True):
            i=r['i'];assert r['rank']==v['rank']and r['quote']==v['q']
            assert final[r['rank']]['menu']and v['id']==final[v['rank']]['key']
            g,s=subject(v)
            action,_=quote(g,s,u,'j',v['q'])
            assert action['path']==v['path'],(i,v['rank'],action['path'],v['path'])
            item=dict(i=i,rank=r['rank'],old=r['old'],room=v['room'],quote=v['q'],cert=r['status'],calls=r['calls'],
                 chance=r['chance'],price='',lower='',other='',gapmin='',gapmax='',terminal='',worst='',source='')
            if i in graphs:
                z=earlier[i];price=review(u,graphs[i],v);upper=price
                assert price==F(r['price'])==F(z['price'])
                wanted=F(higher.get(i,z)['lower']);low=F()
                code='zero'
                if wanted>0:
                    if i in higher and F(higher[i]['old'])<wanted:
                        b=higher[i]
                        unit,n,*_=map(int,u.call(g,'tight',s,*b['cfg']))
                        low=F(n,unit);code='tight'
                    else:
                        for y in z['progress']:
                            if F(y['low'],y['unit'])==wanted:
                                c=below(u,g,s,y['cfg']);low=F(c['low'],c['unit']);code='lower'
                                break
                        if not low:
                            b=next(q[i]for q in bases if F(q[i]['lower'],q[i]['unit'])==wanted)
                            t,_=point8(u,g,s,b['config'])
                            low=F(t['lower'],t['unit']);code='cert'
                assert wanted==low<=price,(i,code,wanted,low,price)
                if i in rivals:
                    checked=rival_price(u,v,rivals[i])
                    upper=F(checked['ev']);assert checked==verified[i]and low<=upper<price-2
                    item['other']=str(upper)
                gap=price-low
                cert='equal'if not gap else'within'if gap<=2 else'over'if price-upper>2 else'unknown'
                item.update(cert=cert,price=str(price),lower=str(low),gapmin=str(price-upper),gapmax=str(gap),
                            terminal=r['terminal'],worst=r['worst'],source=code)
            out.append(item);tally[item['cert']]+=1
            if (NS()-at)/1e9>=xsec+15:
                xsec=(NS()-at)/1e9;print(i,tally,round(xsec,3),timestamp(),flush=True)
    assert tally['equal']==243 and tally['over']==4 and tally['within']==85
    csv8(D/'STOP-PRICE.csv',out)
    save(f'proof/rechecked-{tag}.json',dict(tag=tag,table=hashfile(D/'STOP-PRICE.csv'),tally=dict(tally),seconds=(NS()-at)*1e-9))
    print(tally,round((NS()-at)*1e-9,2),timestamp())
if __name__=='__main__':recheck(*sys.argv[1:])
