"""Light evidence. All summaries refer to physical FULL trajectories."""
from cd2_study import *
def resources():
    census=obj(L/'compatibility.json.gz')
    rows=[dict(zip(census['columns'],v)) for v in census['rows']]
    summaries=[]
    for boss in sorted({x['boss'] for x in rows}):
        pop=[x for x in rows if x['boss']==boss];ok=[x for x in pop if not x['reject']]
        for label,q in [('drawn',pop),('common',ok)]:
            summaries.append(dict(enc=boss,cohort=label,n=len(q),hp=avg(q,'hp'),max_hp=avg(q,'max'),
                relics=avg(q,'relics'),potions=avg(q,'potions'),**{k:sum(k in x['flags'] for x in q)
                   for k in ('revival','offered_tome','empty_slot','enchanted','auto_loss','hp_changed')}))
    table('resources.csv',summaries)
def mechanisms(panel,rs,tag):
    good=[x for x in rs if x['status']=='FULL']
    pairs=[x['metrics'][tag] for x in good]
    ops=[o for x in good for o in x['opps'] if tag=='union' or tag in o['tags']]
    terms=['strict','hit','unknown','ambiguity','no_post','prior_end','Cs','broad','broad_effect','broad_C','visible','visible_C','visible_any']
    if tag in FOCUS:
        terms+=['carry','pair','hand','draw','legal','manual','auto','both_hand','both_draw','both_legal','both_manual',
          'both_permanent','same_turn','same_step','same_path','dual_same_root']
    counts={k:sum(row[k] for row in pairs) for k in terms}
    for key in ('dual','barrier','used','now','never','delayed'):
        counts['choice_'+key]=sum(o[key] for o in ops)
    for key in ('missing','barrier','absent','one_side','inadmissible','actor_only','deployed'):
        counts['route_'+key]=sum(o['status']==key for o in ops)
    hits=[r for r in good if r['metrics'][tag]['hit']]
    return dict(panel=panel,tag=tag,n=len(rs),full=len(good),builds=len({x['h'] for x in good}),roots=sum(x['roots'] for x in good),
       total_C=sum(x['C'] for x in good),choices=len(ops),steps=len({(o['unit'],o['step']) for o in ops}),
       paired_roots=len({(o['unit'],o['step']) for o in ops if o['dual']}),**counts,
       unique=len({r['h'] for r in hits}),win_hit=sum(r['win'] for r in hits),loss_hit=sum(not r['win'] for r in hits),
       win_C=sum(r['metrics'][tag]['Cs'] for r in hits if r['win']),loss_C=sum(r['metrics'][tag]['Cs'] for r in hits if not r['win']),
       per1000=ratio(1000*len(hits),len(rs)),hit_hr=ratio(3600*len(hits),sum(r['paid'] for r in rs)))
def one_summary(panels,summary):
    labels={q['panel']:q for q in summary}
    counts=Counter(x['boss'] for x in envs().values() if x['room']=='Boss')
    result=[]
    for arm in 'ABCDEF':
        rows=[labels['one_'+arm+'_'+boss] for boss in BOSSES]
        for scheme in ('equal','historical'):
            ws=[1/3]*3 if scheme=='equal' else [counts[k]/sum(counts.values()) for k in BOSSES]
            work={}
            for key in ('win_rate','hp','mean_C','entry','first_C','last_C','turns','size','relics'):
                work[key]=sum(q[key]*p for q,p in zip(rows,ws)) if all(q[key]!=None for q in rows) else None
            result.append(dict(arm=arm,scheme=scheme,**work,weights=ws))
    table('weighted.csv',result)
    aggregates=[];conditions=[]
    for a,b in [('B','A'),('C','A'),('D','A'),('E','A'),('E','F')]:
        left={r['env']:r for r in panels['one_'+a]};right={r['env']:r for r in panels['one_'+b]}
        for k in (*BOSSES,'all'):
            joined=defaultdict(list);pos=neg=both=0
            for key in sorted(set(left)&set(right)):
                x=left[key];y=right[key]
                if k!='all' and x['enc']!=k:continue
                assert x['i']==y['i'] and x['search']==y['search']
                if b=='F':assert x['h']==y['h']
                if x['status']!=y['status'] or x['status']!='FULL':continue
                joined[x['i']].append(x['win']-y['win'])
                pos+=x['win']>y['win'];neg+=y['win']>x['win'];both+=x['win']*y['win']
            d=[100*mean(values) for _,values in sorted(joined.items()) if len(values)==(3 if k=='all' else 1)]
            lo,hi=interval(d,26121872)
            aggregates.append(dict(pair=a+'-'+b,enc=k,blocks=len(d),matched=sum(map(len,joined.values())),left_only=pos,
                right_only=neg,both=both,dpp=mean(d) if d else None,low=lo,high=hi))
    table('one-pairs.csv',aggregates)
    for arm in 'BCDE':
        groups0=defaultdict(list)
        for r in panels['one_'+arm]:
            if r['status']=='FULL':groups0[r['i']].append(r)
        sizes=Counter()
        for i,q in groups0.items():
            assert len({x['h'] for x in q})==1
            if len(q)==3:sizes[sum(x['win'] for x in q)]+=1
        conditions.append(dict(arm=arm,complete=sum(sizes.values()),all_loss=sizes[0],one_win=sizes[1],two_wins=sizes[2],
            all_win=sizes[3],across_mixed=sizes[1]+sizes[2]))
    table('cross.csv',conditions)
def sensitivity(pairs,panels):
    seed=read(Z/'lock.json')['bootstrap_seed'];all1=set(d for x in panels['one_E'] for d in x['donors'])
    donors=Counter();used=set();subset=[];independent=[];overlap=0
    for p in sorted(pairs,key=lambda r:digest('subset',r['group'])):
        ds=set(groups()[268+p['i']]['donors']);donors.update(ds)
        if not ds&all1:independent.append(p)
        else:overlap+=1
        if not ds&used:subset.append(p);used.update(ds)
    owners={};cells=Counter()
    for r in pairs:
        for k in ('R','T'):
            env=r[k]['env'];cells[(k,r[k]['boss'],r[k]['side'])]+=1
            assert owners.setdefault(env,r['i'])==r['i']
    info=dict(one_donors=len(all1),two_donors=len(donors),two_links=sum(donors.values()),
        menu_overlap=len(all1&set(donors)),groups_linked=overlap,menu_reused=sum(n>1 for n in donors.values()),
        max_reuse=max(donors.values()),env_distinct=len(owners),env_cross_groups=0,
        subset=[p['i'] for p in subset],isolated=[p['i'] for p in independent])
    emit('overlap.json',info)
    table('actual.csv',[dict(policy=k,boss=b,side=s,n=c) for (k,b,s),c in sorted(cells.items())])
    comparisons=[contrast(rows,name,seed) for name,rows in [('all',pairs),('menu_disjoint',subset),
        ('no_calibration_menu',independent),('changed',[v for v in pairs if not v['same']]),
        ('known',[v for v in pairs if all(v[k]['kind']!='unknown' for k in ('R','T'))])]]
    table('primary.csv',comparisons)
    changes=Counter((p['R']['kind'],p['T']['kind'],p['same']) for p in pairs)
    table('changes.csv',[dict(R=x,T=y,same=int(same),n=count) for (x,y,same),count in sorted(changes.items())])
    return comparisons[0]
def main():
    safe(True);data=reader();panels,pairs=panelize(data)
    resources();summary=[summarize(label,q,len(q)) for label,q in panels.items()]
    table('outcomes.csv',summary);one_summary(panels,summary)
    table('mechanisms.csv',[mechanisms(label,seq,t) for label,seq in panels.items() for t in TAGS])
    primary=sensitivity(pairs,panels);overall=[totals(pairs,k) for k in ('R','T')]
    table('schemes.csv',overall);emit('pairs.json.gz',pairs)
    public=[];events=[];cases=[];fail=[]
    roles=defaultdict(list)
    for p in pairs:
        for k in ('R','T'):
            for u in p[k]['units']:roles[u].append(k)
    for u,x in data.items():
        row={k:v for k,v in x.items() if k not in ('search','battle','donors','opps','events','metrics','clock','bundle','proof','pairs','miss')}
        row.update(scheme=roles[u],bundle=x['bundle']['sha256'],proof=x['proof']['sha256'])
        if x['status']=='FULL':
            row.update({tag:x['metrics'][tag]['post'] for tag in TAGS})
            events.extend(dict(unit=u,**e) for e in x['events'])
        else:fail.append(row)
        public.append(row)
    for tag in FOCUS:
        for name in ('win','loss','end'):
            q=[r for r in data.values() if r['status']=='FULL' and
                    (r['metrics'][tag]['no_post'] if name=='end' else r['metrics'][tag]['hit'] and r['win']==int(name=='win'))]
            sort=sorted(q,key=lambda r:digest('examples',tag,name,r['unit']))
            if q:
                x=sort[0];cases.append(dict(tag=tag,category=name,count=len(q),unit=x['unit'],arm=x['arm'],stage=x['stage'],
                        hp=x['hp'],events=x['events'],clock=x['clock']))
            else:cases.append(dict(tag=tag,category=name,count=0))
    emit('battles.json.gz',compact(public));emit('events.json.gz',compact(events));emit('examples.json',cases)
    emit('unresolved.json',fail)
    # Do not classify two observed losses as inevitable defeat.
    hard=[dict(i=p['i'],h=p['R']['h'],same=p['same'],keys=p['R']['units'],tie=p['T']['units'],
          any_effect=any(data[u]['metrics']['union']['hit'] for k in ('R','T') for u in p[k]['units']))
          for p in pairs if p['R']['kind']==p['T']['kind']=='LL']
    emit('hard.json.gz',hard)
    cov=Counter(r['status'] for r in data.values())
    print(primary,overall,cov,len(hard),flush=True)
    print(put(Z/'tables.json',dict(counts=cov,phases={p:pin(Z/p/'analysis.json') for p in STAGES},readout=pin(Z/'features.json.gz'),
        schemes=overall,main=primary,payments=len(data),hard=len(hard),failures=len(fail))))
if __name__=='__main__':main()
