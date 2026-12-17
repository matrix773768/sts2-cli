"""Only card-kind co-occurrence in training features. No response or test-dependent split."""
from lab15 import *
from collections import defaultdict,Counter
from itertools import combinations

def build():
    f=J13/'training/ordered.json.gz'
    assert sha(f)==read(R14/'results/protocol.json')['order']
    units=defaultdict(dict)
    for x in fast(f)['items']:
        q=x['q']
        units[x['source'],q['seed']][q['id']]=q['digest']
    pairs=set();count=Counter();seen=0
    for i,((group,s),ids) in enumerate(sorted(units.items())):
        if i%256==0:gate()
        path={'old':J12,'new':J13}[group]/'library/train'/f'{s}.json.gz'
        for u in fast(path)['db']:
            if u['id'] not in ids:continue
            assert ids.pop(u['id'])==sig(u)
            menu,=u['menus']
            kinds=sorted(c['kind'] for c in u['start']['deck'])
            pairs.update(combinations(kinds,2))
            for option in menu['options']:
                if option['stored'] is not None:
                    name=option['stored']['kind']
                    pairs.update(tuple(sorted((name,b))) for b in set(kinds))
                count[group]+=1
            seen+=1
        assert not ids
    assert seen==23992 and sum(count.values())==95968
    print('training features',seen,len(units),len(pairs),count,flush=True)
    emit('training_pairs.json.gz',dict(source=sha(f),rows=seen,labels=count,worlds=len(units),pairs=sorted(pairs)))
if __name__=='__main__':build()
