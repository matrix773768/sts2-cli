"""Source denominators, support, coverage and lineage summaries. No reward-based resampling."""
from domain12 import *
from rp_table12 import *
from rp_diversity12 import ordinary,pairs,concentration,fingerprints,OUT,CAT
from rp_pool12 import RULE,PLAN,DOSE
from rp_native12 import files
from stats12 import interval
from statistics import fmean
import itertools,gc
def overview(group):return fast(OUT/(group+'-coverage.json.gz'))
SOURCES=['train','main-breed','old','dev','held']
def summary(block):
    keys=['eligible','evolve_s','eligible_evolve','valid_mutations','distinct_donors','donated','cross_actions','unmatched',
          'trajectories','strong','final','wins','dips','spent','charged_inside']
    summed={k:sum(x['breed'][k] for x in block) for k in keys}
    for role in ('routes','eligible_lineage','back3','direct'):
        n=sum(z[role]['n'] for z in block)
        summed[role]=dict(n=n,top=sum(z[role]['top'] for z in block)/n,
           top3=sum(z[role]['three'] for z in block)/n,mean_eff=fmean(z[role]['effective'] for z in block if z[role]['n']))
    hours=summed['spent']/3600
    summed.update(worlds=len(block),unmeasured=sum(not z['breed']['effective'] for z in block),
        attempts=sum(z['original']['raw'] for z in block),excess=sum(z['original'].get('excess',0) for z in block),
        tried=sum(z['native']['tries'] for z in block),qualified=sum(z['native']['accepted'] for z in block),
        nearest=fmean(z['nearest'] for z in block if z['nearest'] is not None),actual_failures=sum(sum(z['breed']['failed'].values()) for z in block),
        reaching=[sum(bool(z['breed']['stages'][k]) for z in block) for k in range(3)],
        rate=[sum(z['breed']['stages'][k] for z in block)/summed['eligible'] for k in range(3)],
        strong_worlds=sum(z['breed']['strong']>0 for z in block),terminal_worlds=sum(z['breed']['final']>0 for z in block))
    for k in ('input','deck','build','prefix'):
        summed['extra_'+k]=sum(z['new'][k] for z in block)
        summed['per_h_'+k]=summed['extra_'+k]/hours
    return summed
def comparison(data):
    by={(x['seed'],x['tag']):x for x in data}
    seeds=sorted({x['seed'] for x in data})
    def measurements(x):
        b=x['breed']
        return dict(**{'per_h_'+k:v*3600/b['spent'] for k,v in x['new'].items()},
            card_kinds=x['present'],pair_kinds=x['combinations'],native=x['native']['accepted'],
            novel=x['new']['input'],mutations=b['valid_mutations'],reach2=b['stages'][1]/b['eligible'],
            reach3=b['stages'][2]/b['eligible'],strong=b['strong']/b['eligible'],late=b['final']/b['eligible'],
            nearest=x['nearest'],effective=x['eligible_lineage']['effective'])
    diff=[];rows=[]
    for s in seeds:
        x,y=[by[s,k] for k in ['main-h','main-hot']]
        assert x['breed']['initial']==y['breed']['initial']
        assert x['breed']['limit']==y['breed']['limit']==120
        a,b=measurements(x),measurements(y)
        rows.extend(dict(seed=s,tag=t,**z) for t,z in [('H',a),('H-hot',b)])
        diff.append({k:b[k]-a[k] for k in a if a[k]!=None and b[k]!=None})
    table('exploration.csv',rows)
    cmp={}
    for k in a:
        v=np.array([d[k] for d in diff if k in d])
        if len(v):cmp[k]=dict(n=len(v),difference=float(v.mean()),ci=interval(v).tolist(),positive=int((v>0).sum()))
    emit('exploration.json',dict(diff=cmp,**{k:summary([x for x in data if x['tag']==k]) for k in ('main-h','main-hot')}))
def provenance():
    past=fast(OUT/'past.json.gz')
    table('history.csv',past['archive'])
    table('inventory_labels.csv',[dict(rp=x['rp'],phase=x['phase'],nodes=x['nodes'],worlds=x['worlds'],**x['count']) for x in past['labels']])
    reports=[];wr=[];lines=[];traces=[]
    for g in [*SOURCES,'restore']:
        x=overview(g)
        if g=='main-breed':comparison(x['records'])
        for t in x['records']:
            c=t['original']
            p=t['native']
            wr.append(dict(group=g,tag=t['tag'],seed=t['seed'],raw=c['raw'],excess=c.get('excess',0),
                technical=c.get('technical',0),read_fault=c.get('fault',0),verified=c['recovered'],
                physical=c['physical'],unique=c['unique'],tries=p['tries'],eligible=p['accepted'],
                untested=c['physical']-p['tries'],decks=t['menus']['deck'],builds=t['menus']['build'],
                opportunities=c.get('appearances',0),multisets=t['menus']['multisets'],inputs=t['menus']['input'],
                lineages=t['eligible_lineage']['groups'],top=t['eligible_lineage']['top'],
                top3=t['eligible_lineage']['three'],effective=t['eligible_lineage']['effective']))
        if g!='restore':
            lines.extend(x['slices']);traces.extend(x['ancestors'])
        reports.append(dict(group=g,summary=x['records'],fingerprints=fingerprints(x['entries'])))
    table('source_worlds.csv',wr)
    emit('source_details.json.gz',dict(lines=lines,arrivals=traces,reports=reports))
    z=fast(JOB/'design/partition.json')
    # Local paths are represented only by content digests.
    config=read(RULE)
    emit('frozen.json',dict(rules=config,partition=z,rule_hash=sha(RULE),assignment_hash=sha(PLAN),
        extension=fast(JOB/'design/cold-source.json'),history_sha=sha(OUT/'past.json.gz'),catalog=sha(CAT)))
def count_cards(section,rows,universe):
    warm=defaultdict(lambda:defaultdict(set))
    slots=defaultdict(Counter)
    pass_count=0
    for t in rows:
        names=set(t['names']);s=t['seed']
        ls=t['offers'];a=t['history']
        pass_count+=a==3
        for col,values in [('offer',set(ls)),('deck',names),('take',set() if a==3 else {ls[a]})]:
            for c in values:warm[c][col].add(s);slots[c][col]+=1
        # Pair possible in one of the four actual post-claim states. Do not combine alternatives.
        seen=pairs(names)
        added={(min(a,b),max(a,b)) for a in names for b in ls if a!=b}-seen
        for p in seen:warm[p]['deck'].add(s);slots[p]['deck']+=1
        for p in added:warm[p]['offer'].add(s);slots[p]['offer']+=1
        if a!=3:
            for c in names:
                if c==ls[a]:continue
                p=tuple(sorted((c,ls[a])))
                if p in added:warm[p]['take'].add(s);slots[p]['take']+=1
    def row(k):
        d=dict(pool=section)
        if type(k)==tuple:d.update(first=k[0],second=k[1])
        else:d.update(card=k,ordinary=k in universe)
        for field in ('offer','take','deck'):
            d[field]=slots[k][field];d[field+'_worlds']=len(warm[k][field])
        return d
    cards=[row(c) for c in sorted(universe|{x for x in warm if type(x)==str})]
    pair_table=[row(k) for k in sorted([x for x in warm if type(x)==tuple])]
    summary=dict(pool=section,worlds=len({x['seed'] for x in rows}),skip=pass_count,**fingerprints(rows),
       offered=sum(bool(c['offer']) for c in cards),taken=sum(bool(c['take']) for c in cards),
       present=sum(bool(c['deck']) for c in cards),ordinary=len(universe),
       opportunities=sum(c['ordinary'] and c['offer']>0 for c in cards),
       stocked=sum(c['ordinary'] and c['deck']>0 for c in cards),
       zero=[c['card'] for c in cards if c['ordinary'] and not c['offer']],
       sparse=[c['card'] for c in cards if c['ordinary'] and 0<c['offer_worlds']<=3],
       pair_kinds=sum(bool(c['deck']) for c in pair_table),
       pair_offered=sum(bool(c['offer']) for c in pair_table),pairs_taken=sum(bool(c['take']) for c in pair_table),
       pair_common=sum(c['deck_worlds']>=10 for c in pair_table))
    return cards,pair_table,summary
def concentration_rows(group,rows):
    by=defaultdict(list)
    for x in rows:by[x['seed']].append((x['tag'],x['line']))
    ret=[]
    for s,lines in sorted(by.items()):
        c=concentration(lines)
        ret.append(dict(pool=group,seed=s,**c,share=c['top']/c['n'],share3=c['three']/c['n']))
    return ret
def support(questions):
    gc.collect()
    train=fast(JOB/'model/information.json.gz')
    db={v['id']:v for s in SOURCES for v in overview(s)['entries']}
    tables={g:[db[i] for i in ids] for g,ids in train['arms'].items() if g!='Mix-Abs'}
    mix=tables['Mix-Card']
    natural=tables['Natural-Card']
    union=list({t['id']:t for t in mix+natural}.values())
    tables.update(dev=[db[i] for i in train['dev']],held=[db[q['key']] for q in questions],combined=union)
    for g in ('main-h','main-hot','train'):
        tables['eligible-'+g]=[x for x in db.values() if x['tag']==g]
    tables['eligible-old']=[x for x in db.values() if x['tag'].startswith('rp')]
    universe=set(ordinary())
    assert len(universe)==80
    stats=[];cards=[];common=[];worlds=[]
    for section,lst in tables.items():
        c,k,z=count_cards(section,lst,universe)
        stats.append(z);cards.extend(c);common.extend(k)
        worlds.extend(concentration_rows(section,lst))
    table('cards.csv',cards)
    emit('pairs.json.gz',common)
    table('lineages.csv',worlds)
    emit('coverage.json',stats)
    sources={q['id']:q for g in ['K1','dev'] for q in fast(files(g))['questions']}
    rows=[];entries=[]
    for sec in ('Natural-Card','Mix-Card','Mix-K4','dev'):
        if sec not in tables:continue
        cells=Counter()
        for t in tables[sec]:
            q=sources[t['id']];e=q['enemy']
            src='old' if t['tag'].startswith('rp') else t['tag']
            cells[src,t['act'],t['region'],(t['floor']-1)//4,e]+=1
            entries.append(dict(pool=sec,id=t['id'],seed=t['seed'],act=t['act'],floor=t['floor'],
               group=t['tag'],line=t['line'],owner=t['owner'],branch=t['branch'],enemy=e,input=t['input']))
        for (src,a,r,f,e),n in sorted(cells.items()):
            rows.append(dict(pool=sec,source=src,act=a,region=r,band=f,enemy=e,n=n))
    table('composition.csv',rows)
    emit('membership.json.gz',entries)
    keys=('public','input','context','prefix','deck','build')
    domains={'train':union,'dev':tables['dev'],'held':tables['held']}
    overlaps=[]
    for (a,x),(b,y) in itertools.combinations(domains.items(),2):
        assert not {t['seed'] for t in x}&{t['seed'] for t in y}
        overlaps.append(dict(a=a,b=b,**{k:len({t[k] for t in x}&{t[k] for t in y}) for k in keys}))
    emit('intersections.json',overlaps)
    # A counterfactual alternative is trained even when the actual trajectory skipped.
    base={k:{x[k] for x in union} for k in keys}
    names={d for t in union for d in t['offers']+t['names']}
    offered=Counter()
    for c in cards:
        if c['pool']=='combined':offered[c['card']]=c['offer_worlds']
    combos=set()
    menus=set()
    for t in union:
        menus.add(tuple(sorted(t['offers'])))
        combos.update(pairs(t['names']))
        combos.update(tuple(sorted([i,j])) for i in set(t['names']) for j in t['offers'] if i!=j)
    exposure={}
    for x in tables['held']:
        v={k:x[k] in a for k,a in base.items()}
        v.update(rare=min(offered[c] for c in x['offers'])<=3,unseen=bool(set(x['names']+x['offers'])-names),
            offered_novel=any(not offered[c] for c in x['offers']),
            menu_novel=tuple(sorted(x['offers'])) not in menus,
            novel_pair=any(tuple(sorted([i,j])) not in combos for i in x['names'] for j in x['offers'] if i!=j))
        exposure[x['id']]=v
    emit('exposure.json.gz',exposure)
    return exposure
if __name__=='__main__':provenance()
