"""Post-allocation census. Lines, worlds, opportunities and actual appearances have separate denominators."""
from domain12 import *
from rp_index12 import IDX,idxset,fast,put5
from rp_recover12 import roster,libpath
from collections import Counter,defaultdict
from statistics import fmean
from itertools import combinations,combinations_with_replacement
from functools import lru_cache
import numpy as np
import gc
CAT=BASE.with_name('m1-rep-0')/'catalog.json'
OUT=JOB/'review'
def ordinary():
    return sorted(k for k,v in fast(CAT)['cards'].items() if v['registered'] and v['active']
        and v['rarity'] in ('Common','Uncommon','Rare') and not v['multi_only']
        and 'Character(Ironclad)' in v['pools'] and 'V0_113_0' in v['versions'])
def concentration(values):
    c=Counter(values)
    n=c.total()
    return dict(groups=len(c),top=sum(v for _,v in c.most_common(1)),three=sum(v for _,v in c.most_common(3)),
          n=n,effective=n*n/sum(x*x for x in c.values()) if n else None)
def fingerprints(a):
    d={k:len({t[k] for t in a}) for k in ('deck','build','context','prefix','public','input')}
    return dict(n=len(a),multisets=len({tuple(q['names']) for q in a}),**d)
def pairs(names):
    return set(combinations(sorted(set(names)),2))
def nn(nodes):
    if len(nodes)<2:return None
    cols={k:i for i,k in enumerate(sorted({c for x in nodes for c in x['names']}))}
    counts=np.zeros((len(nodes),len(cols)),dtype=np.int16)
    for i,t in enumerate(nodes):
        for k,n in Counter(t['names']).items():counts[i,cols[k]]=n
    total=counts.sum(1)
    vals=[]
    for i in range(0,len(nodes),24):
        d=np.abs(counts[i:i+24,None]-counts[None]).sum(2)/np.maximum(1,total[i:i+24,None]+total[None])
        for j in range(len(d)):d[j,i+j]=np.inf
        vals.extend(d.min(1).tolist())
    return fmean(vals)
def zones(idx,panel):
    tag=idx['tag'];s=idx['seed']
    traj={x['index']:x for x in idx['trajectories']}
    grouped=defaultdict(list)
    accepted={x['keys']['prefix'] for x in panel['db']}
    tried={(v['i'],v['step']) for v in panel['audit']}
    for x in idx['nodes']:
        grouped[x['act'],x['region'],x['line'],x['source']].append(x)
    for (a,r,l,origin),nodes in grouped.items():
        eligible=[x for x in nodes if x['prefix'] in accepted]
        probed=sum((x['owner'],x['step']) in tried for x in nodes)
        yield dict(tag=tag,seed=s,act=a,region=r,line=l,branch=origin,
            role=panel['meta']['role'],trajectories=len({x['owner'] for x in nodes}),
            tried=probed,legal=len(eligible),unknown=len(nodes)-probed,all=fingerprints(nodes),ok=fingerprints(eligible))
def movement(complete,raw):
    z=fast(open_pin(complete['ref']))
    attempts=[fast(open_pin(r)) for r in z['receipts']]
    rows=[x for x in attempts if x['inside'] and x['status'] in ('Death','Victory')]
    e=[x for x in rows if x['source']=='evolve']
    r=Counter()
    for x in e:r.update(x.get('renewal',{}))
    carriers=Counter(x['selected'].get('donor') for x in e if x['selected'].get('donor') is not None)
    trace=Counter()
    for x in e:
        main=x
        while main['origin'] is not None and main['source']=='evolve':main=attempts[main['origin']]
        trace[main['index']]+=1
    return dict(trajectories=len(attempts),eligible=len(rows),spent=z['spent'],limit=z['cap'],over=max(0,z['spent']-z['cap']),
          charged_inside=sum(x['tree'] for x in attempts if x['inside']),eligible_evolve=len(e),evolve_s=sum(x['tree'] for x in e),
          valid_mutations=r['mutate'],cross_actions=r['cross'],inherits=r['inherit'],unmatched=r['unmatched'],
          distinct_donors=len(carriers),donated=carriers.total(),channels=Counter(x['selected']['channel'] for x in e),
          effective=bool(r['mutate']),dips=sum(bool((x.get('lineage') or {}).get('regress')) for x in e),
          stages=[sum(x['act']>=i for x in rows) for i in [1,2,3]],strong=sum(bool(x.get('marks')) for x in rows),
          final=sum(len(x.get('marks',[]))>=2 for x in rows),wins=sum(x['status']=='Victory' for x in rows),
          failed=Counter(x['status'] for x in attempts if x['inside'] and x['status'] not in ('Death','Victory')),
          initial=rows[0]['trace'] if rows and rows[0]['index']==0 else None)
def scan(group):
    name=OUT/(group+'-coverage.json.gz')
    if name.exists():return
    records=[];slices=[];entries=[];ancestors=[]
    source_index=idxset('old' if group=='restore' else group)
    idx=fast(source_index)
    panel=fast(roster(group))
    if group in ['pilot-breed','main-breed']:
        history=fast(JOB/'study'/(group.split('-')[0]+'.json'))
        arms={(x['arm'],x['seed']):x for x in history['rows']}
    db={f['path']:f for f in panel['refs']}
    for i,ref in enumerate(idx['refs']):
        if i%100==0:
            gate(0,False)
            gc.collect()
        z=fast(open_pin(ref));s=z['seed'];tag=z['tag']
        key='test'+tag if group=='restore' else tag
        path=libpath(key,s)
        assert pin(path)==db[path.relative_to(ASSET).as_posix()]
        src=fast(path)
        passed=[u['keys'] for u in src['db']]
        known={x['prefix'] for x in z['nodes']}
        assert all(x['prefix'] in known for x in passed)
        slices.extend(zones(z,src))
        routes=z['trajectories']
        # Attribute a physical menu once to its first owner. Keep repeated ancestors separately.
        lead=concentration(x['line'] for x in passed)
        lineage=concentration(x['line'] for x in routes)
        prefix=concentration(x['a3'] for x in routes)
        stem=concentration(x['direct'] for x in routes)
        row=dict(tag=tag,seed=s,role=src['meta']['role'],original=z['counts'],native=src['meta'],
           menus=fingerprints(passed),pre=fingerprints(z['nodes']),failures=Counter(str(x['reason']) for x in src['audit'] if x['reason']),
           routes=lineage,back3=prefix,direct=stem,eligible_lineage=lead)
        lines=defaultdict(list)
        for t in routes:lines[t['source'],t['line'],t['act']].append(t)
        for (source,l,a),v in lines.items():
            ancestors.append(dict(tag=tag,seed=s,source=source,line=l,act=a,n=len(v),victory=sum(t['status']=='Victory' for t in v),
                appearances=sum(t['menus'] for t in v),introduced=sum(t['new'] for t in v)))
        if group.endswith('-breed'):
            orig='pilot' if group.startswith('pilot') else 'train'
            original=fast(libpath(orig,s))['db']
            stock=[v['keys'] for v in original]
            row.update(breed=movement(arms[tag,s],z),nearest=nn(passed),
                new={k:len({x[k] for x in passed}-{x[k] for x in stock}) for k in ('deck','build','input','prefix')},
                present=len({c for x in passed for c in x['names']}),offered=len({c for x in passed for c in x['offers']}),
                combinations=len({k for x in passed for k in pairs(x['names'])}))
        records.append(row)
        for u in src['db']:
            x=u['keys']
            entries.append(dict(id=u['id'],tag=tag,seed=s,act=x['act'],region=x['region'],floor=x['floor'],
                line=x['line'],owner=x['owner'],branch=x['source'],names=x['names'],offers=x['offers'],
                history=x['choice'],deck=x['deck'],build=x['build'],input=x['input'],public=x['public'],
                context=x['context'],prefix=x['prefix']))
    print(group,len(records),len(slices),len(entries),flush=True)
    put5(name,dict(records=records,slices=slices,ancestors=ancestors,entries=entries,
        sources=[pin(source_index),pin(roster(group))]))
if __name__=='__main__':
    for g in sys.argv[1:]:scan(g)
