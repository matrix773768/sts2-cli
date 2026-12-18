"""Human-scale rollups and compact public evidence. No source seeds in Git."""
from reports import *
def compact(rows):
    keys=list(dict.fromkeys(k for row in rows for k in row))
    return dict(columns=keys,rows=[[r.get(k) for k in keys] for r in rows])
def report():
    safe(True)
    data=read_summary();panels=splitpanels(data);lock=read(Z/'lock.json')
    rates=[];ctx=[];funnel0=[];route=[];engagement=[];popular=[];losses=[];resource=[]
    for label,(seq,n) in panels.items():
        ok=[x for x in seq if x['status']=='FULL']
        ctx.append(context(label,seq,n))
        for tag in TAGS:
            rates.append(main_rates(label,seq,n,tag))
            route.extend(route_totals(label,ok,tag))
        for tag in rules():funnel0.append(funnel(label,ok,tag))
        for tag in FOCUS:
            pairs=Counter(tuple(v) for x in ok for v in x['pairs'][tag])
            for (k,l),count in pairs.most_common(12):
                popular.append(dict(panel=label,tag=tag,left=k,right=l,n=count))
            for name in rules()[tag][1]:
                rows=[[e for e in x['events'] if e['use']==name] for x in ok]
                carried=sum(any(p[1]==name for p in r['pairs'][tag]) for r in ok)
                engagement.append(dict(panel=label,tag=tag,use=name,paired=carried,observed=sum(map(bool,rows)),
                    after=sum(any(e['post'] for e in evs) for evs in rows),strict=sum(any(e['state']=='strict' for e in evs) for evs in rows),
                    hit=sum(any(e['state']=='strict' and e['post'] for e in evs) for evs in rows),
                    ambiguous=sum(any(e['state']=='unknown' for e in evs) for evs in rows)))
        for x in ok:
            for tag in FOCUS:
                m=x['metrics'][tag]
                if m.get('loss') not in ('unpaired','hit'):
                    losses.append([label,x['unit'],tag,m['loss'],m.get('unused')])
            for e in x['events']:
                if e['state']=='strict' and not e['post']:
                    resource.append(dict(panel=label,unit=x['unit'],tag=e['tag'],use=e['use'],source=e['source'],at=e['at'],
                        prior=e['before'],same_turn=e['ends_now'],win=x['win'],hp=x['hp']))
    pairs,share=comparisons(panels)
    print(share['complete'],share['disjoint'],flush=True)
    bs=lock['B'];a=set(lock['A']);all_b=set(sum(bs.values(),[]));both={k:len(set(bs[k+'-block'])&set(bs[k+'-exhaust'])) for k in ['natural','open']}
    share.update(A_B_reuse=len(all_b&a),B_overlap=both,B_unique=len(all_b),distinct_assignments=len(data))
    battles=[];events=[];failures=[];cases=[];controls=[];miss=Counter()
    for uid,x in data.items():
        base={k:v for k,v in x.items() if k not in ('donors','pairs','opps','events','metrics','miss','bundle','checks','clock','error','revive')}
        base.update(A=int(uid in a),B=[k for k in bs if uid in bs[k]],packet=x['bundle']['sha256'])
        if x['status']=='FULL':
            miss.update(x['miss'])
            base['paired']=[k for k,v in x['pairs'].items() if v]
            base['tags']=[tag for tag in FOCUS if x['metrics'][tag]['hit']]
            base['unknown']=[tag for tag in FOCUS if x['metrics'][tag]['unknown']]
            for k in ('hit','strict','Cs','broad','broad_C','visible','unknown','post'):
                base['union_'+k]=x['metrics']['union'][k]
            events.extend(dict(unit=uid,**e) for e in x['events'])
            if uid in a:controls.append(x)
        else:failures.append(dict(unit=uid,status=x['status'],stop=x.get('stop'),receipt=x['bundle']['sha256']))
        battles.append(base)
    eff=read(Z/'effective.json')
    for row in eff['changes']:
        failures.append(dict(unit=row['id'],status='pre_W_rejected',stop='HP_after_start',receipt=row['old']['sha256'],retest=row['status']))
    for label,match in [
        ('exhaust_hit',lambda r:r['metrics']['exhaust']['hit']),
        ('block_hit',lambda r:r['metrics']['block']['hit']),
        ('unused_pair',lambda r:any(r['metrics'][t]['loss']=='not_both_played' for t in FOCUS) and not r['metrics']['union']['broad_effect']),
        ('used_no_link',lambda r:any(r['metrics'][t]['loss']=='both_used_no_link' for t in FOCUS) and not r['metrics']['union']['strict']),
        ('barrier',lambda r:any(o['status']=='barrier' for o in r['opps'])),
        ('ends',lambda r:r['metrics']['union']['no_post'] and r['win'])]:
        options=[x for x in controls if match(x)]
        y=min(options,key=lambda x:digest('example',label,x['unit']),default=None)
        if y:
            cases.append(dict(label=label,eligible=len(options),id=y['unit'],arm=y['arm'],C=y['clock'],pairs={k:y['pairs'][k] for k in FOCUS},
                events=y['events'],opportunities=y['opps'],win=y['win'],hp=y['hp'],steps=y['steps']))
        else:cases.append(dict(label=label,eligible=0))
    print('primary',[r for r in pairs if r['scope']=='issued' and r['tag']=='union'],flush=True)
    for name,rs in [('counts',ctx),('rates',rates),('flow',funnel0),('routes',route),('pairs',pairs),('receivers',engagement),
                    ('popular',popular),('ending',resource),('exceptions',failures)]:
        if rs:table(name+'.csv',rs)
    emit('overlap.json',share);emit('cases.json',cases)
    emit('events.json.gz',compact(events));emit('battles.json.gz',compact(battles))
    print(put(Z/'tables.json',dict(features=pin(Z/'features.json.gz'),evidence=pin(Z/'evidence.json'),dropped=miss,issues=failures,
         losses=stable(Z/'losses.json.gz',losses),panels={k:[x['unit'] for x in v[0]] for k,v in panels.items()})))
if __name__=='__main__':report()
