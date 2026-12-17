"""Assemble a single stable, source-stratified, world-rotating sequence. No outcomes enter ordering."""
from lab13b import *
from rp_evidence13 import ARCHIVE
from rp_native12 import files,done
import check12 as raw
import heapq,math
from collections import Counter,defaultdict
from fractions import Fraction
ORDER=JOB/'training/ordered.json.gz'
def block(r):
    q=r['q']
    return (r['source'],q['act'],q['region'],(q['floor']-1)//4,q['enemy'].split('_')[-1])
def ordered(items):
    groups=defaultdict(lambda:defaultdict(list))
    for v in items:groups[block(v)][v['q']['seed']].append(v)
    flows={}
    for b,worlds in groups.items():
        ids=sorted(worlds,key=lambda s:sig(['13b-world',b,s]))
        for sub in worlds.values():sub.sort(key=lambda r:sig(['13b-menu',r['q']['id']]))
        flows[b]=[worlds[s][i] for i in range(max(map(len,worlds.values()))) for s in ids if i<len(worlds[s])]
    # Midpoints of each stratum's quota intervals implement proportional interleaving.
    positions=sorted((Fraction(2*i+1,2*len(sub)),sig(['13b-layer',b]),i,b) for b,sub in flows.items() for i in range(len(sub)))
    return [flows[b][i] for _,_,i,b in positions]
def supplement():
    b=fast(done('K1'));spec=fast(files('K1'))
    assert b['complete'] and b['lock']==pin(files('K1')) and b['n']==len(spec['tasks'])
    items=[];bad=[]
    for q,t,r,a in zip(spec['questions'],spec['tasks'],b['refs'],b['audit'],strict=True):
        assert t['id']==q['id'] and t['g']=='K1' and t['n']==1 and sig(t)==a['task']
        if 'partial' in a:
            bad.append(q['id']);continue
        data=fast(open_pin(r))
        assert data['t']==t and data['config'] and t['moves']==[[0],[1],[2],[3]]
        assert [v['a'] for v in data['rows']]==[0,1,2,3] and all(v['k']==0 and v['h']=='N' for v in data['rows'])
        items.append(dict(q=q,source='new',receipt=r,task=a['task'],y=[v['net'] for v in data['rows']]))
    return items,bad
def make():
    rules=read(RULE)
    for f,h in rules['scripts'].items():assert sha(HERE/f)==h
    z=fast(ARCHIVE)
    old=[r for r in z['items'] if r['source']=='old']
    dev=[r for r in z['items'] if r['source']=='dev']
    assert len(old)==11996 and len(dev)==400
    sizes=rules['sizes'][:]
    fresh,missing=supplement() if sizes[-1]>11996 else ([],[])
    items=ordered(old+fresh)
    assert len({r['q']['input'] for r in items})==len(items)
    assert all(r['q']['n']==1 and len(r['y'])==4 for r in items)
    assert not ({r['q']['seed'] for r in items}&{r['q']['seed'] for r in dev})
    eligible=len(items)>=.95*sizes[-1] and len(items)>sizes[-2]
    sizes[-1]=len(items)
    stamps=[]
    total=Counter(map(block,items))
    for k in sizes:
        rows=items[:k]
        freq=Counter(r['q']['seed'] for r in rows)
        got=Counter(map(block,rows))
        stamps.append(dict(menus=k,labels=k*4,sequence=sig([r['q']['id'] for r in rows]),
            worlds=len(freq),max_per_world=max(freq.values()),deck=len({r['q']['deck'] for r in rows}),
            builds=len({r['q']['build'] for r in rows}),inputs=len({r['q']['input'] for r in rows}),
            allocation=[[b,got[b],n*k/len(items)] for b,n in sorted(total.items())],
            variation=sum(abs(got[b]/k-n/len(items)) for b,n in total.items())/2))
    return dict(sizes=sizes,eligible=eligible,items=items,dev=dev,stats=stamps,missing=missing,
                refs=[pin(RULE),pin(ARCHIVE)]+([pin(done('K1'))] if fresh else []))
if __name__=='__main__':
    gate()
    data=make()
    assert data['eligible']
    if not ORDER.exists():put5(ORDER,data)
    assert fast(ORDER)==orjson.loads(orjson.dumps(data))
    print([(u['labels'],u['worlds'],u['variation']) for u in data['stats']],flush=True)
