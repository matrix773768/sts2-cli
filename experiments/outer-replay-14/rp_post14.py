"""Count distinct after-pick decks and builds in each locked pool. No tensor encoding or combat."""
from codec14 import *
from pools14 import pools
import csv

def run():
    safe()
    gc.disable()
    members=fast(LAST/'membership.json.gz')
    tasks=fast(ORDER)['items']
    by=defaultdict(list)
    for i,row in enumerate(tasks):
        q=row['q']
        by[row['source'],q['seed'],q['tag']].append(i)
    hashes=[None]*len(tasks)
    for ix,((source,seed,tag),indices) in enumerate(sorted(by.items())):
        if ix%200==0:safe()
        library=HIST13 if source=='new' else OLD
        batch={x['id']:x for x in fast(library/f'library/{tag}/{seed}.json.gz')['db']}
        for i in indices:
            m=members[i]
            calls=batch[m['id']]
            assert sig(calls)==tasks[i]['q']['digest']
            item=[]
            for k,expected in enumerate(m['post']):
                public=r.view(calls,(k,))
                assert sig(public)==expected
                item.append((sig(public['deck']),sig([public['deck'],public['relics']]),expected))
            assert len(item)==4
            hashes[i]=item
    out=[]
    with (LAST/'profiles.csv').open(encoding='utf8') as f:prior={int(r['menus']):r for r in csv.DictReader(f)}
    for pool,ids in pools().items():
        decks=set();builds=defaultdict(set);pub=set();queries=set()
        for i in ids:
            m=members[i]
            for deck,build,key in hashes[i]:
                decks.add(deck)
                builds[build].add(m['seed'])
                pub.add(key)
                queries.add((key,m['enemy']))
        record=dict(after_deck=len(decks),after_build=len(builds),shared_builds=sum(len(ss)>1 for ss in builds.values()),
                    after_public=len(pub),unique_enemy_query=len(queries))
        if pool in ('full','half'):
            assert all(int(prior[len(ids)][k])==v for k,v in record.items())
        out.append(dict(pool=pool,**record))
    table('post.csv',out)
    print(out,flush=True)
if __name__=='__main__':run()
