"""Alternate denominators. Definition is deliberately invariant to order, current HP and draws."""
from ctx8 import *
from collections import Counter
from statistics import mean
def deck(t):return tuple(sorted(t['deck']))
def setup_key(t):return (deck(t),tuple(sorted(k for k,v in t['relics'])),tuple(sorted(t['pots'])))
def run():
    preflight()
    with (D/'SCOPE.csv').open(encoding='utf8')as f:scope=list(csv.DictReader(f))
    rows=read(Z/'census.gz')
    assert len(scope)==len(rows)==8192
    for r,x in zip(rows,scope):assert r['rank']==x['rank'] and r['donor']==x['donor'] and r['area']==x['area']
    density=Counter(deck(r)for r in rows)
    out=[]
    for k in ('All','Normal','Weak','Repeated','Unique','Transfer','Multi'):
        pool=[(r,t)for r,t in zip(rows,scope)if k in ('All',r['room'])or
                (k=='Repeated'and density[deck(r)]>1)or(k=='Unique'and density[deck(r)]==1)or
                (k=='Transfer'and t['source']=='transfer')or(k=='Multi'and r['targets']>1)]
        for label in ('panel','s6','s7','menu','quoted','done','fast'):
            subset=[r for r,t in pool if label=='panel'or int(t[label])]
            if not subset:continue
            decks=Counter(deck(r)for r in subset);variants=Counter(setup_key(r)for r in subset)
            item=dict(group=k,stage=label,n=len(subset),donors=len({r['donor']for r in subset}),
                      decks=len(decks),loadouts=len(variants),kinds=len({c.rstrip('+') for r in subset for c in r['deck']}),
                      levels=len({c for r in subset for c in r['deck']}),relics=len({c for r in subset for c,_ in r['relics']}),
                      potions=len({c for r in subset for c in r['pots']}),areas=len(set(r['area'] for r in subset)),
                      average_length=mean(len(r['deck'])for r in subset),average_types=mean(len(set(r['deck'])) for r in subset),
                      average_relics=mean(len(r['relics'])for r in subset),enchanted=sum(bool(r['eq'])for r in subset),
                      zone_changes=sum(any(r['mod'])for r in subset))
            out.append(item)
            if k=='All':print(label,item['n'],item['decks'],item['loadouts'],item['levels'],item['areas'])
    all_decks=set(density)
    supported=Counter(deck(r)for r,t in zip(rows,scope)if int(t['menu']))
    print('all/some/none',sum(supported[k]==density[k]for k in all_decks),
        sum(0<supported[k]<density[k]for k in all_decks),sum(not supported[k]for k in all_decks))
    csv8(D/'MIX.csv',out)
if __name__=='__main__':run()
