"""Read back paired new conditions, prefix and policy. Root names are not supplied to search."""
from contrast2 import *
def report(src='contrasts',title='MOMENTS'):
    plan=get(src+'/spec.json')
    rows=[];rates=[];head=[];cases={}
    for x,arms in plan['roles'].items():
        r=oldrows()[x];data={};bootmap={}
        for task in get(f'{src}/schedule/{x}.json'):
            a=task['a'];side=task['side']
            events=[];vals=[];hdr=None;cursor=[]
            for j in range(0,plan['total'],16):
                z=get(f'{src}/labels/{x}-{a}-{side}-{j}.gz')
                assert [number(plan['stream'],r['key'],j+i)for i in range(len(z['B']))]==z['conditions']
                if hdr is not None:assert hdr==z['A'][0]
                hdr=z['A'][0]
                vals.extend(b[1] for b in z['B'])
                assert all(b[2] for b in z['B'])
                t=[dict(zip(EV,e,strict=True))for e in z['E']]
                assert all(e['path']==hdr[2]and e['length']==hdr[3] for e in t if e['tick']==0)
                events.extend(t)
            for b,g in task['labels']:
                assert (b,g)not in data
                data[b,g]=vals
                quotes=get(f'{src}/quotes/{x}-{b}.gz')
                d=decode(quotes)
                if g not in ('Script','Policy'):
                    assert (d['word'],d['length'])==tuple(hdr[2:4])
                if g=='Live':
                    # Count only matches to actual, expanded conditional
                    # decisions. Exact forced passages and unopened states
                    # have a separate code. No quote is a control signal.
                    seen=[e for e in events if e['tick']>0 and e['size']and e['quote']>=0 and e['owner']>0]
                    first={}
                    for idx,e in enumerate(events):
                        if e['tick']==0:at=idx
                        if e['tick']>0 and e['size']and e['quote']>=0 and e['owner']>0:first.setdefault(at,e)
                    swaps=[e for e in seen if not e['endpoint']]
                    focal=dist2(quotes)
                    labels=[v[1]for v in quotes['track']]
                    initial=labels[0];top=d['j']
                    h=quotes['F'][top]
                    rates.append(dict(rank=x,arm=b,stops=len(events),observed=len(seen),retained=sum(e['endpoint']for e in seen),
                            reroutes=len(swaps),changed=sum(not e['order']for e in seen),linked_reps=len(first),first_flip=sum(not e['endpoint']for e in first.values()),
                            same_state_price_diff=fmean((e['price']-e['quote'])/1e9 for e in seen)if seen else ''))
                    head.append(dict(rank=x,arm=b,winner=top,commit=d['word'],length=d['length'],script=' '.join(map(str,code(h))),
                                     initial=initial[6],price=d['quote']/1e9,base=h[8]/1e9,updates=quotes['entries'],moves=d['m'],changes=d['switches'],
                                     dual=int(top>=quotes['V'][0][-1]),**{k:focal[k]for k in 'reach1 reach2 reach3 reach4 heavy shuffle phase'.split()}))
        base='Base'if 'Base'in arms else arms[0]
        for a in arms:
            diff={}
            for protocol in ('G1','Common','Live','Script','Policy'):
                if (a,protocol)not in data:continue
                vals=data[a,protocol]
                diff[protocol]=fmean(vals)
                ref=data[base if protocol in ('G1','Common','Live')else a,protocol if protocol in ('G1','Common','Live')else 'Live']
                g=boot(dict(enumerate(l-r for l,r in zip(ref,vals,strict=True))),seed='conditional',reps=4000)
                diff.update({protocol+'_'+k:g[k]for k in ('gain','ci025','ci975','help','hurt')})
            rows.append(dict(rank=x,arm=a,reference=base,n=plan['total'],**diff))
        cases[x]=data
        print(x,' '.join(f"{v['arm']}/{v['Common']:.2f}/{v['Live']:.2f}"for v in rows if v['rank']==x))
    if title!='no':
        table(title+'.csv',rows);table(title+'-REROUTES.csv',rates);table(title+'-QUOTES.csv',head)
    return cases
if __name__=='__main__':report(*sys.argv[1:])
