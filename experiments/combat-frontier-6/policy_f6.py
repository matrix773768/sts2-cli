"""Public menu and valuation only. Independent of historical data and physical harness."""
from statistics import fmean
from math import isfinite
BASE=dict(mode=0,limit=192,samples=4,width=7,key=613473110,margin=1.,detail=False,audit=False,late=True)
def menu(q,cfg):
    b=q['board']
    old=q['old']
    intent=[(e['kind'],e['attack'])for e in b['enemies']if e['hp']>0]
    gate=cfg['mode']
    assert gate in (1,2)
    choices=[];types=[];examples=[];duplicates=0
    def add(path,kind,reason=None):
        nonlocal duplicates
        if kind!='incumbent' and q['actions'][path[0]]['action'].startswith('DiscardPotion'):return
        if path in choices:
            duplicates+=1
            return
        if len(choices)>=cfg['width']:return
        choices.append(path)
        types.append(kind)
        examples.append(reason)
    add(old,'incumbent')
    events=[r for r in q['prefixes']if r.get('event')]
    now=[r for r in events if not r['prefix']and r['binding']['kind']in ('card','potion')]
    later=[r for r in events if r['prefix'] and r['binding']['kind']in ('card','potion')]
    def event(x):
        return x['prefix']+[x['reveal_action']]
    def sample_option(rows,kind):
        for r in rows:
            if event(r)not in choices:
                before=len(choices)
                add(event(r),kind,[r['event'],r['binding']])
                if len(choices)>before:return
    # Both controls preserve an existing alternative reaching a real C or terminal.
    complete=q['routes']
    def other():
        for p in complete:
            if p not in choices and p[0]!=old[0]:
                add(p,'legacy')
                return
    source=next((x for x in events if event(x)==old),None)
    nonempty=[r for r in later if r['event']=='unknown_draw']
    prepared=nonempty or later
    if gate==2:
        # Keep one prefix for which an immediate use of the same card also exists.
        common=[r for r in prepared if any(v['binding']['card']==r['binding']['card']
            and v['binding']['kind']==r['binding']['kind'] for v in now)]
        pairs=sorted(common or prepared,key=lambda r:len(r['prefix']))
        if pairs:
            branch=pairs[0];sample_option(pairs,'prepared')
            first=[x for x in now if x['binding']['card']==branch['binding']['card']and
                   x['binding']['kind']==branch['binding']['kind']]
            sample_option(first,'immediate')
        if q['frontier']:
            # A public choice after dealing with incoming pressure. Require actual
            # positive-cost payment, not just a number in the energy field.
            ordered=sorted(q['frontier'],key=lambda w:(w['energy'],w['edge']))
            w=next((w for w in ordered if w['path']+[w['spend'][0]]!=old),ordered[0])
            add(w['path']+[w['spend'][0]],'pay',w)
            add(w['path']+[w['stop']],'stop',w)
        if not pairs:sample_option(now,'immediate')
        if not complete:
            ends=[r for r in events if r['prefix'] and r['binding']['kind']=='end_turn']
            sample_option(ends,'settle')
            sample_option([r for r in ends if r['prefix'][0]!=old[0]],'settle')
        other()
        if q['frontier'] and len(choices)+2<=cfg['width']:
            early=min(ordered,key=lambda w:(len(w['path']),w['edge']))
            add(early['path']+[early['spend'][0]],'pay',early)
            add(early['path']+[early['stop']],'stop',early)
        if len(choices)>1:sample_option(prepared,'prepared')
    else:
        other()
        if source or not complete:sample_option(now,'immediate')
    assert all(p and not any(len(p)>len(event(r)) and p[:len(event(r))]==event(r)for r in events)for p in choices)
    return dict(words=choices,kinds=types,witness=examples,inspect=cfg['audit'],intent=intent,
        active=len(q['frontier']),immediate=len(now),prepared=len(later),det=len(complete),duplicates=duplicates)

def value(q,offer,lane,cfg):
    rows=q['samples']
    assert len(rows)==len(offer['words'])
    ends=[r['bound']for a in rows for r in a if r.get('bound')is not None]
    assert all(x['phase']=='PlayerTurnStart' and not x['terminal']for x in ends)
    prices=iter(lane.score(dict(c_menu=[dict(end=x)for x in ends],deck=q['deck']))[1]if ends else [])
    records=[];values=[];risk=[]
    for word,samples in zip(offer['words'],rows,strict=True):
        priced=[];replies=[]
        for r in samples:
            if 'error'in r:
                assert r['error']=='horizon',r
                replies.append(dict(error=r['error']))
                continue
            assert r['played'][:len(word)]==word
            bound=r['bound'];terminal=r['settled']
            c=next(prices) if bound is not None else None
            if terminal is None:
                assert c is not None
                score=c
            elif c is None or cfg['late']:score=terminal
            else:score=c
            assert isfinite(score)
            priced.append(score)
            z=r['after']
            t=r['handoff']
            replies.append(dict(score=score,c=c,c_hp=bound['hp']if bound else None,terminal=terminal,
                after=z and [z['hp'],z['pending'],z['legal']],spent=len(r['played']),
                handoff=t and [t['hp'],t['energy'],t['block'],t['attack'],t['pending'],t['legal'],t['hand']],
                second=r['second']and r['second']['binding']['action']))
        values.append(fmean(priced)if len(priced)==len(samples)else None)
        records.append(replies)
        risk.append(sum(v.get('terminal')==0 for v in replies))
    assert next(prices,None)is None
    valid=[i for i,v in enumerate(values)if v is not None]
    best=max(valid,key=lambda i:values[i])if valid else 0
    pick=0
    if values[0]is not None and values[best]-values[0]>cfg['margin']:
        pick=best
    return dict(pick=pick,values=values,raw=best,evidence=records,risk=risk,cCount=len(ends))
