"""Read verified trajectories. Matching a menu is never a prerequisite for an effect."""
from cd import *
import effects
from functools import lru_cache
from itertools import product
@lru_cache(maxsize=1)
def rules():
    return read(Z/'design.json')['rules']
def pairings(names):
    return {k:sorted([[a,b] for a in l if a in names for b in r if b in names and a!=b]) for k,(l,r) in rules().items()}
def opportunities(a,rows,unit):
    w=a['world'];quotes={q['step']:q for q in a['info']['b_receipts']}
    allowed=[{k:tuple(r['hand'][i][:2]) for k,i in r['cards']} for r in rows]
    taken=[v.get(r['raw']) for v,r in zip(allowed,rows)]
    tags={tag:set(sum(rules()[tag],[])) for tag in FOCUS}
    for rec in w['search_log']:
        t=rec['step'];row=rows[t];current=set(allowed[t].values())
        o=rec['options'];n=len(o);scores=rec.get('scores');q=quotes.get(t,{})
        final=rec.get('ending_recovery',{}).get('executed',rec.get('chosen',rec.get('chance_override')))
        top=q.get('chosen',rec.get('chosen',rec.get('score_only')))
        if final!=None:
            path=o[final]['actions']
            assert w['tape'][t:t+len(path)]==path
        else:
            path=[row['raw']]
            assert row['raw']==rec['actor']
        ok=[i for i,opt in enumerate(o) if not opt['end'].get('terminal') or opt['end']['hp']>0] or list(range(n))
        if scores:assert len(scores)==n and top==max(ok,key=scores.__getitem__)
        else:assert top==None and final==None
        missing=any(p is None for p in row['paths'])
        choices=[{tuple(c[1:3]) for c in p or ()} for p in row['paths']]
        if len(choices)!=n+len(rec['prefixes']):missing=True
        if final!=None and not missing:assert set(taken[t:t+len(path)])-{None}==choices[final]
        for card in sorted(current):
            kind,level=card
            cats=[k for k,g in tags.items() if kind in g]
            if not cats:continue
            pos=[i for i in ok if card in choices[i]];neg=[i for i in ok if card not in choices[i]]
            present=any(card in c for c in choices[:n]);bar=any(card in c for c in choices[n:])
            dual=bool(scores and pos and neg)
            label='missing' if missing else ('barrier' if bar else 'absent') if not present else 'inadmissible' if not pos else 'one_side' if not dual else 'actor_only' if final==None else 'deployed'
            used=card in taken[t:t+len(path)];late=card in taken[t+len(path):];played=card in taken
            yield dict(unit=unit,step=t,card=kind,level=level,tags=cats,status=label,eligible=bool(pos),barrier=bar,appears=present,
                dual=dual,scored=bool(pos and scores),actor=rec['actor'],actual=row['raw'],actor_use=allowed[t].get(rec['actor'])==card,
                deployed=final,top=top,top_use=(top in pos if scores else None),top_first=(o[top]['actions'][0] if scores else None),
                top_diff=bool(scores and o[top]['actions'][0]!=row['raw']),quote=q.get('quote'),override=q.get('applied'),
                margin=scores[top]-q['quote'] if q.get('quote')!=None else None,
                now=card==taken[t],used=used,delayed=not used and late,never=not played,earlier=card in taken[:t],
                future_unused=not used and not late,first_legal=not any(card in ls.values() for ls in allowed[:t]))
def coverage(trace,items):
    deck={c['kind'] for c in trace['root']['entry']['deck']}
    hand=set();legal=set();manual=set();draw=set();auto=set();gen=set();permanent=set();perma_legal=set()
    all_events=[*trace['first']];strength=0;power_up=False
    for row in trace['rows']:
        names=[c[0] for c in row['hand']];hand.update(names)
        assert len(row['ids'])==len(names)
        for raw,i in row['cards']:
            legal.add(names[i])
            if int(row['ids'][i].split()[2])>=0:perma_legal.add(names[i])
        all_events.extend(row['events'])
        assert row['events'].count('C')==len(row['cs'])
        for raw,i in row['cards']:
            if raw==row['raw']:assert any(s.startswith('manual '+names[i]+' ') for s in row['events'])
    for ev in all_events:
        s=ev.split()
        if s[0]=='draw':draw.add(s[1])
        if s[0]=='generate':gen.add(s[1])
        if s[0]=='manual':
            manual.add(s[1])
            if int(s[3])>=0:permanent.add(s[1])
        if s[0]=='auto':auto.add(s[1])
        if s[0]=='power' and s[1]=='Strength' and int(s[2])>0 and s[6].startswith('Player'):strength+=1
    entry=pairings(deck);results={}
    for tag,(l,r) in rules().items():
        labels=set(l+r)
        def both(names):
            return any(a in names and b in names for a,b in entry[tag])
        metrics={k:int(bool(names&labels)) for k,names in dict(carry=deck,hand=hand,draw=draw,legal=legal,manual=manual,
                 auto=auto,generated=gen,permanent_play=permanent).items()}
        metrics.update(pair=int(bool(entry[tag])),both_hand=int(both(hand)),both_draw=int(both(draw)),
            both_legal=int(both(legal)),both_manual=int(both(manual)),both_permanent=int(both(permanent)),both_legal_deck=int(both(perma_legal)))
        if tag in FOCUS:
            metrics.update(effects.summarize(items,tag))
            assert not metrics['strict'] or metrics['pair']
            # Loss labels are only for the assigned entrance pairs. Event evidence outranks search diagnostics.
            metrics['loss']=('unpaired' if not metrics['pair'] else 'hit' if metrics['hit'] else 'unresolved' if metrics['ambiguity']
                else 'no_later_C' if metrics['strict'] else 'both_used_no_link' if metrics['both_manual']
                else 'not_both_in_hand' if not metrics['both_hand'] else 'not_both_legal' if not metrics['both_legal'] else 'not_both_played')
        results[tag]=metrics
    results['union']=effects.summarize(items,'union')
    return results,entry,dict(strength=strength,auto=len(auto),generated=len(gen),lizard=all_events.count('lizard'),fairy=all_events.count('fairy'))
def analyze(x):
    t=x['assignment'];p=dict(unit=t['unit'],arm=t['arm'],key=t['i'],status=x['status'],started=int(x['started']),
        cpu=x['cpu_ns']/1e9,init=x.get('init_ns',0)/1e9,witness=x.get('witness_ns',0)/1e9,wall=x['seconds'])
    if x['status']!='FULL':
        partial=x.get('partial',x.get('answer',{}))
        return dict(p,stop=partial.get('world',{}).get('status'),error=x['failure'][-480:],battle=partial.get('cpu_ns',0)/1e9)
    a=x['answer'];f,=a['world']['settled'];tr=x['trace'];rows=tr['rows']
    e=effects.track(tr,rules());ms,ps,other=coverage(tr,e['events'])
    assert all(x['source']['pairs'].get(k,[])==v for k,v in ps.items())
    assert len(e['clock'])==len(f['cs'])
    opportunities0=list(opportunities(a,rows,p['unit']))
    loss=[]
    for tag in FOCUS:
        if ms[tag]['loss']=='not_both_played':
            need=set(sum(ps[tag],[]));targets=[r for r in opportunities0 if r['card'] in need and r['never']]
            ms[tag]['unused']=('no_root' if not targets else 'dual' if any(r['dual'] for r in targets) else
                 'candidate' if any(r['appears'] for r in targets) else 'barrier' if any(r['barrier'] for r in targets) else 'absent')
    names=[v['kind'] for v in x['pre']['entry']['deck']]
    return dict(p,**other,h=x['source']['canonical'],order=x['source']['ordered'],donors=x['source']['donors'],n=len(names),
            encounter=f['enc'],turns=rows[-1]['turn'],steps=len(rows),C=len(f['cs']),win=int(f['win']),hp=f['hp'],entry=f['entry'],
            potions=f['potions'],revive=a['summary']['revive'],b=a['conditional']['submitted'],calls=len(a['world']['search_log']),
            battle=a['cpu_ns']/1e9,metrics=ms,pairs=ps,opps=opportunities0,**e)
