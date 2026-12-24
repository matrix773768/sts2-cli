"""Conservative offline F/F1 path classifier. Standard library, Python 3.10+.
Input is one JSON object per line with 'id' and a list 'events'.
An adapter must supply real legal sets and stable instance IDs, not slot numbers.
"""
import json,sys

def classify(events):
    primary=None
    changes=peak=segments=forced=total=returns=0
    visited=set()
    unknown=False
    log=[]
    for step,e in enumerate(events):
        kind=e['kind']
        if kind in ('reveal','turn'):
            segments+=1
            changes=0
            primary=None
            visited.clear()
            continue
        if kind in ('other','special','known_draw','replan','area','random_target'):
            continue
        if kind=='unknown':
            unknown=True
            continue
        if kind!='ordinary':
            raise ValueError(kind)
        target=e['target']
        legal=e['legal']
        if not isinstance(legal,list) or not all(isinstance(i,str) and i for i in legal):
            raise ValueError("legal must contain stable instance IDs")
        if target not in legal or len(set(legal))!=len(legal):
            raise ValueError("inconsistent legal target set")
        if primary is None:
            reason='initial'
        elif target==primary:
            reason='hold'
        elif primary not in legal:
            reason='forced'
            forced+=1
            visited.clear()
        else:
            reason='switch'
            changes+=1
            total+=1
            returns+=int(target in visited)
            peak=max(peak,changes)
        log.append(dict(step=step,kind=reason,previous=primary,current=target,used=changes))
        visited.add(target)
        primary=target
    evaluable=not unknown and bool(log)
    return dict(ordinary=len(log),forced=forced,changes=total,max_per_segment=peak,
                returns=returns,unknown=unknown,observed_boundaries=segments,
                F=peak==0 if evaluable else None,F1=peak<=1 if evaluable else None,log=log)

if __name__=='__main__':
    with open(sys.argv[1],encoding='utf-8-sig') as f:
        for line in f:
            if line.strip():
                x=json.loads(line)
                print(json.dumps(dict(id=x["id"],**classify(x["events"]))))
