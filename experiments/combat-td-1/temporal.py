"""Act 2/3 temporal raw interface, with no act-1 intent graph enabled by default."""
from library import *
RULESCOPE='no certified four-turn rule graph for act 2 or 3'
def materialize(history,act):
    assert act in (2,3) and history
    records=defaultdict(list)
    for b,slots in history:
        assert public_fields(b)
        if slots is None:continue
        assert len(slots)==len(b['enemies'])==len(set(slots))
        for slot,e in zip(slots,b['enemies']):
            records[slot].append([b['turn'],e['kind'],e['hp']>0,e['intent'],e['visible_intents'],
                                  e['previous_intent'],e['consecutive'],e['attack'],e['powers']])
    b,slots=history[-1]
    out=[]
    for i,e in enumerate(b['enemies']):
        slot=None if slots is None else slots[i]
        preview,hits=e['attack'] if e['attack'] is not None else (None,None)
        out.append(dict(slot=slot,alive=e['hp']>0,kind=e['kind'],shown=e['visible_intents'],intent=e['intent'],
                        evidence=records.get(slot,[]),last=e['previous_intent'],consecutive=e['consecutive'],
                        powers=e['powers'],preview=preview,hits=hits,base=None,
                        phase=None,future=[None]*3,mask=dict(instance=slot is not None,
                        history=slot is not None and len(records.get(slot,[]))>1,
                        shown=bool(e['visible_intents']) or e['intent'] is not None,
                        attack=preview is not None,powers=True,base=False,phase=False,future=False,
                        rules=False,trigger=False)))
    return dict(round=b['round'],turn=b['turn'],enemies=out,rule_scope=RULESCOPE)
