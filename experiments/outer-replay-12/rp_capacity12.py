"""Read-only historical capacity audit. No role in choosing the training data or checkpoints."""
from domain12 import *
from rp_table12 import *
from rp_support12 import count_cards,ordinary,overview
from rp_index12 import idxset
from collections import defaultdict

def run():
    gate(0,False)
    with (RES/'historical_recovery.csv').open(encoding='utf8',newline='') as f:
        verified={(t['tag'],int(t['seed'])):t for t in csv.DictReader(f)}
    assert all(int(r['untested'])==int(r['rejected'])==0 for r in verified.values())
    groups=defaultdict(list)
    for ref in fast(idxset('old'))['refs']:
        z=fast(open_pin(ref))
        tag,s=z['tag'],z['seed']
        assert len(z['nodes'])==int(verified[tag,s]['n'])
        for t in z['nodes']:
            entry=dict(t,seed=s,tag=tag,history=t['choice'])
            groups[tag].append(entry)
            groups['historical'].append(entry)
    summaries=[];cards=[];pairs=[]
    universe=set(ordinary())
    natural=overview('train')['entries']
    backgrounds={k:{x[k] for x in natural} for k in ('deck','build','input','context','public')}
    for k,items in groups.items():
        c,p,d=count_cards(k,items,universe)
        d['absent_from_natural']={v:len({x[v] for x in items}-a) for v,a in backgrounds.items()}
        summaries.append(d);cards.extend(c);pairs.extend(p)
    table('recovered_cards.csv',cards)
    emit('recovered_pairs.json.gz',pairs)
    emit('recovered_capacity.json',summaries)
    print('capacity',groups.keys(),len(groups['historical']),flush=True)
if __name__=='__main__':run()
