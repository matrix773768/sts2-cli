"""Build the portable ordered episode index, without modifying any native evidence."""
from pathlib import Path
from collections import Counter
from copy import deepcopy
from controls7 import read
from metrics7 import write_csv
from hashlib import sha256
import gzip,orjson

ROOT=Path(__file__).resolve().parent/'results'
def sig(v):
    return sha256(orjson.dumps(v,option=orjson.OPT_SORT_KEYS)).hexdigest()

def summarize():
    problems=read(ROOT/'problems.json.gz')
    data=read(ROOT/'observations.json.gz')
    chance=read(ROOT/'chance.json.gz')
    problems.update(chance['examples'])
    data['chance']=chance['data']
    output={}
    details=[]
    all_ids=set()
    canonical=set()
    world=set()
    cells=0
    train=read(ROOT/'training.json.gz')['meta']['names']
    for name,blocks in data.items():
        ids=set()
        used=set()
        labels=Counter()
        for b in blocks:
            t=b['t']
            key=sig(t)
            assert key not in output
            u=problems[t['id']]
            desc=[]
            for j,moves in enumerate(t['moves']):
                state=deepcopy(u['start'])
                for m,pick in zip(u['menus'],moves,strict=True):
                    a=m['options'][pick]
                    if pick!=3:
                        state['deck'].append(a['stored'])
                        state['instances'].append(a['uid'])
                desc.append(sig(state))
                ident=sig([state['deck'],state['instances'],state['native_counters']])
                ids.add(ident)
                if name!='chance':
                    all_ids.add(ident)
                    canonical.add(sig([sorted(state['deck'],key=sig),sorted(state['native_counters'],key=sig)]))
                series=b['rows'][j*t['n']:(j+1)*t['n']]
                for x in series:
                    assert x['a']==j
                    labels.update(labels=1,won=x['won'],progress=int(x['z'] is not None),net_healing=int(x['net']<0))
            output[key]=dict(id=t['id'],ordered=desc,preflight=u['preflight'],location=f"samples/{name}/{u['seed']}/{key[:24]}.json",
                             config=b['config'],receipt=b['receipt'],payload=b['payload'])
            used.add(t['seed'])
            labels.update(actions=len(t['moves']),blocks=1,streams=t['n'])
        if name!='chance':
            world.update(used)
            cells+=labels['blocks']
        details.append(dict(group=name,training=int(name in train),worlds=len(used),ordered_builds=len(ids),**labels))
    print('P0 worlds, blocks, ordered, canonical',len(world),cells,len(all_ids),len(canonical),flush=True)
    return output,details

if __name__=='__main__':
    result,summary=summarize()
    dst=ROOT/'ordered.json.gz'
    if dst.exists():assert read(dst)==result
    else:
        tmp=dst.with_suffix('.stage')
        tmp.write_bytes(gzip.compress(orjson.dumps(result,option=orjson.OPT_SORT_KEYS),compresslevel=5,mtime=0))
        tmp.rename(dst)
    write_csv(ROOT/'coverage.csv',summary)
