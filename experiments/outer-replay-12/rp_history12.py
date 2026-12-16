"""Historical registration of measured keys. No score import into any RP12 supervision."""
from domain12 import *
from rp_register7 import fast
from rp_pool5 import put5
from rp_query7 import ALL
from collections import Counter
import gc
KEYS=JOB/'design/prior.json.gz'
def history():
    engine=set();actor=set();report=[]
    for i,code in enumerate((SEVEN,EIGHT,NINE,TEN,ELEVEN),7):
        manifest=read(code/'results/manifest.json')
        for name,h in sorted(manifest.items()):
            if not name.startswith('observations') or not name.endswith('.json.gz'):continue
            path=code/'results'/name
            assert sha(path)==h
            d=fast(path)
            batches=d if i<=9 else {d['g']:[b for t in d['blocks'] for b in t['shards']]}
            for tag,rows in batches.items():
                stats=Counter()
                worlds=set();nodes=set()
                for b in rows:
                    t=b['t'] if 't' in b else b['task']
                    worlds.add(t['seed']);nodes.add(t['id'])
                    for x in b['rows']:
                        engine.add(str(x['key']));actor.add(int(x['actor']))
                        mode=x.get('h','N' if t.get('hp')=='full' else 'other')
                        stats[mode]+=1
                        if mode=='N' and t['moves']==[[0],[1],[2],[3]]:stats['single']+=1
                report.append(dict(rp=i,phase=tag,nodes=len(nodes),worlds=len(worlds),count=stats,sha=h))
            del d,batches
        if i>=10:
            for role in (['pilot','held','five'] if i==10 else ['pilot','held']):
                data=old(role+'.json.gz',code)
                for x in data['lock']['keys']:
                    engine.add(str(x['key']));actor.add(int(x['actor']))
                del data
        gc.collect()
        print(i,len(engine),len(actor),flush=True)
    for x in old('keys.json.gz',NINE)['keys']:
        engine.add(str(x['key']));actor.add(int(x['actor']))
    corpus=old('corpus.json.gz',EIGHT)
    for b in corpus['data']['train']+corpus['data']['dev']:
        for x in b['N']:
            engine.add(str(x['key']));actor.add(int(x['actor']))
    for src in [SEVENTH,EIGHTH]:
        index=fast(src/'inventory.json.gz')
        for items in ALL.values():
            for enemy in items:
                f='engineering/'+enemy+'.json.gz'
                p=src/f
                assert index[f]==[p.stat().st_size,sha(p)]
                for x in fast(p)['data']:
                    engine.add(str(x['label']['key']));actor.add(int(x['label']['actor']))
    put5(KEYS,dict(registered=report,keys=sorted(engine),actors=sorted(actor),reusable=0))
if __name__=='__main__':
    gate()
    if not KEYS.exists():history()
