"""Extra native evidence and cross-checks, independent of the route choice sampler."""
from cards import *
from concurrent.futures import ProcessPoolExecutor
from rp_census import target
import gc
def setup():gc.disable()
def check_events(arg):
    phase,ref,typ=arg
    e=fast(ref);raw=fast(e['decisions'])
    base=defaultdict(Counter);miss=Counter()
    for tag,events in e['events'].items():
        n='train' if phase=='train' else 'P0' if tag=='P0' else 'W'
        rs=raw['rows'][tag];ts=defaultdict(list)
        for i,x in enumerate(rs):
            z=dict(x['cards']).get(x['raw'])
            if z!=None:
                k,l,t=x['hand'][z][:3]
                if t=='Power' or k in DRAW or k in STR or k in CTRL:ts[k].append(i)
        by=defaultdict(set);flash=defaultdict(list);hit=defaultdict(list)
        for i,es in events:
            for y in es:
                parts=y.split(':');m,k=parts[:2]
                if m=='flash':flash[k].append(i)
                if m=='hit':hit[k].append(i)
                if k not in typ:continue
                if m=='play':by[k].add('auto' if parts[3]=='1' else 'manual')
                if m=='draw':by[k].update(('draw','normal' if parts[3]=='1' else 'outside'))
                if m=='generated':by[k].add('generated')
        for k in sorted(set(by)|set(ts)):
            v=base[n,k]
            v.update(by[k])
            if k not in ts:
                if 'manual' in by[k]:miss[n,k,'event_only']+=1
                continue
            if 'manual' not in by[k]:miss[n,k,'action_only']+=1
            t=ts[k][0];power=target(k);p=dict(rs[t]['power'])
            v['physical']+=1
            v['with_auto']+=int('auto' in by[k]);v['with_generated']+=int('generated' in by[k])
            if typ[k]!='Power':continue
            v['later_turn']+=int(any(x['turn']>rs[t]['turn'] for x in rs[t+1:]))
            if t+1==len(rs):continue
            nxt=dict(rs[t+1]['power'])
            if nxt.get(power,0)<=p.get(power,0):continue
            v['established']+=1
            v['flash_after']+=int(any(a>t for a in flash[power]))
            v['hook_after']+=int(any(a>t for a in hit[k]))
            if p.get(power,0)>0:continue
            v['fresh_status']+=1
            v['fresh_flash']+=int(any(a>t for a in flash[power]))
            v['fresh_hook']+=int(any(a>t for a in hit[k]))
            v['fresh_on_later_turn']+=int(any(x['turn']>rs[t]['turn'] and dict(x['power']).get(power,0)>0 for x in rs[t+1:]))
    return dict(base),miss
def main():
    safe(True)
    types={r['id']:r['type'] for r in csv.DictReader((OUT/'coverage.csv').open(encoding='utf8')) if r['unit']=='card'}
    types={k:v for k,v in types.items() if v=='Power' or k in DRAW|CTRL or k in STR}
    totals=defaultdict(Counter);errors=Counter()
    tasks=[(phase,ref,types) for phase in ('train','main') for ref in read(Z/phase/'events.json')['refs']]
    with ProcessPoolExecutor(4,initializer=setup) as pool:
        for a,miss in pool.map(check_events,tasks,chunksize=2):
            for k,r in a.items():totals[k].update(r)
            errors.update(miss)
    assert not errors,errors
    report=[]
    for (n,k),v in sorted(totals.items()):
        fields='manual physical auto draw normal outside generated with_auto with_generated'.split()
        if types[k]=='Power':
            fields+=' later_turn established fresh_status fresh_on_later_turn'.split()
            if k in HOOK:fields+=' hook_after fresh_hook'.split()
            if k in ('ViciousCard','JugglingCard','StoneArmor','DemonFormCard','CrimsonMantle','HelloWorldCard','CallOfTheVoid'):
                fields+=' flash_after fresh_flash'.split()
        report.append(dict(policy=n,card=k,**{x:v[x] for x in fields}))
    table('events.csv',report)
    # Count each step once per mechanism. One step can expose several card-level choices.
    agg=defaultdict(Counter);evidence=[]
    for f in fast(read(Z/'main/allocation.json')['opportunities']):
        for name,opps in f['opportunities'].items():
            n='P0' if name=='P0' else 'W';by=defaultdict(list)
            for q in opps:
                if not q['legal']:continue
                for tag in q['tags']:by[q['step'],tag].append(q)
            for (t,tag),opts in by.items():
                a=agg[n,tag];a['legal']+=1
                a['no_option']+=int(not any(r['option'] for r in opts))
                a['barrier_only']+=int(not any(r['appears'] for r in opts) and any(r['barrier'] for r in opts))
                a['dual']+=int(any(r['dual'] for r in opts))
                a['deployed_dual']+=int(any(r['dual'] and r['deploy']!=None for r in opts))
                a['deployed_use']+=int(any(r['dual'] and r['deploy']!=None and r['used'] for r in opts))
                a['B']+=int(opts[0]['applied']!=None);a['B_override']+=int(bool(opts[0]['applied']))
    table('distinct_steps.csv',[dict(policy=n,tag=g,**a) for (n,g),a in sorted(agg.items())])
    print('event types',len(types),'errors',errors,flush=True)
if __name__=='__main__':main()
