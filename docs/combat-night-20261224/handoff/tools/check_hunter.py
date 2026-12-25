"""TRACE-1 CP arithmetic probe. Prints hypotheses for separate native replay.
Input is the archived public trace. Never use this table as an action policy.
"""
import argparse, csv, gzip, hashlib, itertools, json, sys
from pathlib import Path
from queue_depth import PIN

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def probe(data):
    require(hashlib.sha256(data).hexdigest() == PIN, 'TRACE-1 source changed')
    cp = json.loads(gzip.decompress(data))['runs']['CP']
    states, cards = cp['states'], cp['cards']
    root = states[cp['root']]
    hand = dict(zip('ABCDE', [cards[i] for i in root['hand']]))
    require([c['id'] for c in hand.values()] == [
        'Stomp','SwordBoomerang','TwinStrike','MoltenFist','ThrummingHatchet'
    ],'unexpected hand')
    events=cp['events']
    after={v['at']:states[v['state']] for v in events if v['type']=='after'}
    stops={v['at']:v['why'] for v in events if v['type']=='stop'}
    # Local hypothesis only. No energy gain, no generated cards, one vulnerable enemy.
    def damage(c,k):
        scale=2 if k==2 else 1
        hits={'SwordBoomerang':3,'TwinStrike':2}.get(c['id'],1)
        return max(0,c['dmg']+3-k)*scale*3//2*hits
    seen=terminal=0
    for e in events:
        if e['type']!='step':
            continue
        pre=states[e['pre']]
        kind,slot,_=cp['actions'][pre['menu'][e['code']]]
        if kind!='card':
            continue
        c=cards[pre['hand'][slot]]
        k=5-len(pre['hand'])
        t=e['at']
        remaining=pre['enemy']['hp']-damage(c,k)
        require(c['cost']==(max(0,3-k) if c['id']=='Stomp' else 1),f'cost at {t}')
        if t in after:
            require(remaining==after[t]['enemy']['hp'],f'hp at {t}')
            seen+=1
        else:
            require(stops[t]=='terminal' and remaining<=0,f'stop at {t}')
            terminal+=1
    require((seen,terminal)==(98,2),'unexpected coverage')
    print(f'Observed HP deltas checked: {seen}. Lethal checks: {terminal}.',file=sys.stderr)
    result=[]
    for triple in itertools.permutations('BCDE',3):
        line=''.join(triple)+'A'
        total=sum(damage(hand[c],k) for k,c in enumerate(line))
        if total>=root['enemy']['hp']:
            result.append((line,total,'unverified_no_potion'))
    require(len(result)==6,'expected six arithmetic hypotheses')
    return sorted(result,key=lambda v:(-v[1],v[0]))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('trace',type=Path)
    lines=probe(parser.parse_args().trace.read_bytes())
    w=csv.writer(sys.stdout,lineterminator='\n')
    w.writerow(['order','predicted_damage','status'])
    w.writerows(lines)
