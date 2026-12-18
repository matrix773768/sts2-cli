from evidence1 import *
def batches(p,data,order):
    counts=[];exposure=[];units=defaultdict(set)
    flat=[(j,k) for j,r in enumerate(data) for k in range(r['C'])]
    for ref in read(p/'trained.json')['blocks']:
        v=load(ref);name=v['name'];a=name[0]
        with np.load(open_pin(v['data'])) as f:
            indices=f['draw']
        freq=Counter(flat[i] for i in indices.flatten())
        assert sum(freq.values())==40960
        for j,k in freq:
            assert role(data[j],a) and k in data[j]['licensed']
            units[name].add((j,k))
        for g in (*TIERS,'all'):
            sides=[(j,r) for j,r in enumerate(data) if role(r,a) and (g=='all' or r['room']==g)]
            for src in ['all','natural','plain','persistent','open']:
                part=[(j,r) for j,r in sides if src=='all' or r['source']==src]
                if not part:continue
                spots=[(j,k) for j,r in part for k in r['licensed']]
                rep=[freq[ix] for ix in spots]
                def covers(pred):return sum(freq[j,k] for j,k in spots if pred(data[j],k))
                def unique(pred):return sum(freq[j,k]>0 for j,k in spots if pred(data[j],k))
                z=Counter()
                for j,k in spots:z[data[j]['env']]+=freq[j,k]
                m=sum(rep)
                if src=='all':assert m==40960//(1 if g=='all' else 2)
                first=lambda r,k:k==r['first']
                actual=lambda r,k:r['mask'][k]=='Y' and bool(r['actions'])
                counts.append(dict(model=name,room=g,source=src,slots=m,available=len(rep),drawn=sum(v>0 for v in rep),
                    roots=sum(v>0 for v in z.values()),peak=max(z.values(),default=0),peak_share=max(z.values(),default=0)/m if m else None,
                    Y=covers(lambda r,k:r['mask'][k]=='Y'),B=covers(lambda r,k:r['mask'][k]=='B'),
                    first=covers(first),first_C=unique(first),changed_post=covers(actual),changed_C=unique(actual),
                    strict=covers(lambda r,k:any(k in b for b in r['post'].values())),
                    strict_C=unique(lambda r,k:any(k in b for b in r['post'].values()))))
                if rep:counts[-1].update(dict(zip(['min','p25','median','p90','p99','max'],np.quantile(rep,[0,.25,.5,.90,.99,1]))))
            if g!='all':continue
            for strict in [True,False]:
                sets=defaultdict(set);field='post' if strict else 'played'
                for j,r in sides:
                    for tag,subset in r[field].items():
                        for k in subset:sets[tag].add((j,k))
                for tag,u in sets.items():
                    keep=[v for v in u if v[1] in data[v[0]]['licensed']]
                    exposure.append(dict(model=name,evidence=field,tag=tag,raw=len(u),licensed=len(keep),
                       distinct=sum(freq[t]>0 for t in keep),appearances=sum(freq[t] for t in keep),roots=len({j for j,k in keep if freq[j,k]})))
    table('sampling.csv',counts);table('exposure.csv',exposure)
    return units
def main():
    safe(True);gc.disable()
    p=Z/'main';rows=load(read(p/'checked.json')['readout']);lane,h=ft.scorer();probes=[]
    for j,r in enumerate(rows):
        if not j%256:safe(True);print(j,len(probes),flush=True)
        enrich(r,lane,h,probes)
    units=batches(p,rows,None)
    frames=[]
    for a in ['N','G','E','physical','shared','allowed','changed','no_change','extra']:
        part=[r for r in rows if (role(r,a) if a in ('N','G','E') else {'physical':True,'allowed':r['explore'],'changed':bool(r['actions']),
            'no_change':r['explore'] and not r['actions'],'extra':r['kind']=='extra','shared':r['kind']=='shared'}[a])]
        for g in ('all',*TIERS):
            for source in ('all','natural','persistent','open','plain'):
                sub=[r for r in part if (g=='all' or r['room']==g) and (source=='all' or r['source']==source)]
                if sub:frames.append(dict(arm=a,room=g,source=source,**summarize(sub)))
    table('production.csv',frames)
    if probes:table('visibility.csv',probes)
    pairs=defaultdict(dict);strata=defaultdict(Counter);examples=[]
    def update(name,val,stage,inc=1):strata[name,str(val)][stage]+=inc
    for j,r in enumerate(rows):
        if r['kind'].startswith('pair'):pairs[r['entry']][r['kind'][-1]]=r
        if not r['explore']:continue
        pool=[('room',r['room']),('source',r['source']),('win',r['win']),('J',r['J']),('enc',r['enc']),('length',len(r['actions']))]
        for g,v in pool:
            for k,n in [('allowed',1),('opportunity',int(r['opportunity'])),('changed',int(bool(r['actions']))),('zero',int(not r['licensed']))]:
                update(g,v,k,n)
        for step,tag in r['offered']:update('label',tag,'offered')
        for tag in {v for _,v in r['offered']}:update('label',tag,'offered_roots')
        for tag in {v['tag'] for v in r['actions']}:update('label',tag,'changed')
        for i,v in enumerate(r['actions']):
            activated={c[1] for c in v['cards']};post=r['directed'][i]
            kept=post&r['licensed']
            family=v['tag'].split('/')[0]
            known=family in ('block','exhaust')
            strict=[e for e in r['events'] if e['state']=='strict' and family==e['tag'] and e['at'][0]>=min(v['step']+c[0] for c in v['cards'])]
            subset=set(k for e in strict for k in e['post'])&kept
            for g,k in [*pool,('channel',v['channel']),('gap',gap_group(v)),('label',v['tag']),('family',family),*[('card',c) for c in activated]]:
                z=strata[g,str(k)]
                z.update(dict(fragments=1,post=int(bool(post)),post_C=len(post),licensed_post=int(bool(kept)),licensed_C=len(kept),
                     in_batch=sum(any((j,k) in units['E'+str(s)] for s in TRAIN) for k in kept),
                     win=r['win'],loss=1-r['win'],terminal=int(not post)))
                if known:z.update(dict(eligible_strict=1,strict=int(bool(strict)),strict_C=len(subset)))
    table('mechanisms.csv',[dict(by=g,value=k,**v) for (g,k),v in sorted(strata.items())])
    paired=[]
    for i,d in pairs.items():
        e,g=d['E'],d['G'];assert e['root']==g['root']
        if not e['actions']:assert e['tape']==g['tape'] and e['trace']==g['trace']
        paired.append(dict(unit_E=e['unit'],unit_G=g['unit'],source=e['source'],room=e['room'],enc=e['enc'],
           hp_E=e['hp'],hp_G=g['hp'],delta=e['hp']-g['hp'],new_win=e['win']-g['win'],changed=int(bool(e['actions'])),
           suffix_E=e['mask'].count('Y'),steps=len(e['actions']),label=e['actions'][0]['tag'] if e['actions'] else None))
    assert len(paired)==64
    table('paired-production.csv',paired)
    for sign in (1,-1):
        ids=[v for v in paired if sign*v['delta']>0]
        if not ids:continue
        row=max(ids,key=lambda v:(sign*v['new_win'],sign*v['delta']))
        record=dict(summary=row)
        for a in 'EG':
            r=next(r for r in rows if r['unit']==row['unit_'+a])
            record[a]={k:r[k] for k in ('packet','actions','mask','turn','plays','events','win','potions','trace','J','end')}
        examples.append(record)
    emit('cases.json',examples)
    totals=Counter(k for r in rows for k,v in r['reasons'].items() for _ in range(v))
    emit('events.json',dict(reasons=totals,full=read(p/'checked.json')['summary'],strict=Counter(e['tag'] for r in rows for e in r['events'] if e['state']=='strict'),
         match=sum(bool(r['success']) for r in rows),unknown=sum(e['state']=='unknown' for r in rows for e in r['events']),
         barrier=sum(v['channel']=='barrier' for r in rows for v in r['actions']),probes=len(probes),
         windows=Counter(len(r['actions']) for r in rows if r['explore'])))
    print(len(paired),totals,flush=True)
if __name__=='__main__':main()
