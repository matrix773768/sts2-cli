"""Natural histories, never attaching outcome or causal labels to pre-choice features."""
from outer import *
from menus import half,hpband
from statistics import median
from itertools import product
MENU='main/menus-5e4f5354.json'
FULL=('Death','Boss2Clear')
def histories():
    index=read(Z/MENU);assert sha(CE/'menus.py')==index['code']
    for block in index['parts']:
        yield from fast(block)['rows']
def csvfile(name):
    with (OUT/name).open(encoding='utf8') as f:return list(csv.DictReader(f))
def light(name,rows):
    cols=dict.fromkeys(k for r in rows for k in r)
    buf=io.StringIO()
    w=csv.DictWriter(buf,fieldnames=list(cols),lineterminator='\n');w.writeheader()
    for row in rows:
        w.writerow({k:rp_table12.dumps(v).decode() if isinstance(v,(dict,tuple,list)) else v for k,v in row.items()})
    rp_table12.publish(name+'.csv.gz',gzip.compress(buf.getvalue().encode(),compresslevel=6,mtime=0))
def eligible(q):
    return q['autonomous'] and q['legal'] and not q['legal_own']
def entry(q):return q['first_legal']==q['t']
def fates(g,fights,pilot):
    offers=g['offers'];h=g['changes'];uid=g['id']
    full=g['status'] in FULL
    face={v['target'] for v in offers};can=[q for q in offers if eligible(q)]
    pair=next((x for x in h if all(x['after'])),None)
    names={k for row in h for k in row['add']}
    sides=[[q for q in can if q['target']==k] for k in AB]
    matches=list(product(*sides))
    distinct=any(x['group']!=y['group'] for x,y in matches)
    simultaneous=[(x,y) for x,y in matches if x['group']==y['group']]
    exclusive=any(x['group'][0]=='r' and not any(set(AB)<=set(u) for u in (x.get('bundle') or [])) for x,y in simultaneous)
    same_shop=any(x['source']=='shop' for x,y in simultaneous)
    shop_cover=any(x['source']=='shop' and any(s[0]==t[0] and s[3] and t[3] and s[2]>=s[1]+t[1]
                     for s in x['quotes'] for t in y['quotes']) for x,y in simultaneous)
    refused=[x for x in can if x['with_at']!=None and not x['taken']]
    no_money=[v for v in offers if v['source']=='shop' and not v['legal']]
    missed_first=any(x['first_legal']<y['first_legal'] and not x['taken'] and not x['legal_mate'] and x['group']!=y['group']
                     for a,b in matches for x,y in [(a,b),(b,a)])
    if not full:label='unresolved'
    elif pair:label='completed'
    elif refused:label='held_then_declined'
    elif distinct or same_shop:label='separate_legal'
    elif exclusive:label='exclusive'
    elif no_money:label='inaccessible'
    elif len(face)==2:label='repeat_only_side'
    elif face:label='one_visible'
    else:label='neither'
    assert not full or label!='one_visible' or len(face)==1
    joint=pair['t'] if pair else None
    hard=[t for t,_,both,a,b in g['hard'] if both]
    after=[t for t,_,both,a,b in g['hard'] if pair and t>joint]
    assert not fights or pair
    assert all(int(b['step']) in hard for b in fights)
    first=next((x for x in h if x['add']),None)
    indirect=('transform','indirect')
    def src(x):
        if not x:return
        if 'indirect' in x['source']:return 'random_power' if x['action']=='EventChoice' else 'relic_effect'
        return x['source'][0]
    out=dict(id=uid,status=g['status'],uncertain=g['uncertain'],pilot=int(uid in pilot),end_act=g['act'],end_floor=g['floor'],
       fate=label,A_seen=int(A in face),B_seen=int(B in face),A_ever=int(A in names),B_ever=int(B in names),
       A_legal=len(sides[0]),B_legal=len(sides[1]),distinct=int(distinct),same_exclusive=int(exclusive),
       same_shop=int(same_shop),quoted_sum_fits=int(shop_cover),missed_first=int(missed_first),
       refused_A=sum(v['target']==A for v in refused),refused_B=sum(v['target']==B for v in refused),
       inaccessible=len(no_money),lost_any=int(any(x['removed'] for x in h)),
       first_gain=first['t'] if first else None,first_name='+'.join(first['add']) if first else None,first_source=src(first),
       both_step=joint,both_floor=pair['floor'] if pair else None,both_act=pair['act'] if pair else None,
       order=('A_B' if pair['before'][0] else 'B_A' if pair['before'][1] else 'together') if pair else None,
       completion=src(pair),passive_first=int(bool(first and set(first['source'])&set(indirect))),
       passive_last=int(bool(pair and set(pair['source'])&set(indirect))),
       lost_pair=int(any(x['t']>joint and not all(x['after']) for x in h) if pair else False),
       hard_total=len(g['hard']),hard_after=len(after),hard_held=len(hard),eligible_fights=len(fights))
    for key in ('both_hand','both_legal','both_used','active','joint_start','gain','attacked','later_C'):
        out[key]=sum(b[key]=='True' for b in fights)
    return out
def follow(g,kind):
    # Landmark is an actual decision with neither card yet acquired. Future visibility on actual path only.
    for k,other in (AB,AB[::-1]):
        choices=[v for v in g['offers'] if v['target']==k and eligible(v) and not v['mate'] and entry(v)
               and (kind=='any_entry' or v['source']=='standard')]
        if not choices:continue
        q=choices[0]
        if any(x['t']<q['t'] and x['add'] for x in g['changes']):continue
        if kind=='any_entry' and any(x['t']<q['choice'] and x['add'] for x in g['changes']):continue
        # Repeated inventory views do not count as new offers.
        later=[v for v in g['offers'] if v['target']==other and v['t']>q['choice'] and v['group']!=q['group']]
        same=any(v['target']==other and v['t']==q['t'] for v in g['offers'])
        other_gain=[x for x in g['changes'] if x['t']>q['choice'] and other in x['add']]
        seen=int(bool(later));gain=int(bool(other_gain));legal=int(any(v['legal'] and v['autonomous'] for v in later))
        done=g['status']=='Boss2Clear'
        yield dict(id=g['id'],kind=kind,first=k,taken=q['taken'],step=q['choice'],same=int(same),seen=seen,
            legal=legal,held_legal=int(any(v['with_at']!=None for v in later)),gain=gain,
            pair=int(any(x['t']>q['choice'] and all(x['after']) for x in g['changes'])),
            dead_no_view=int(not done and not seen),clear_no_view=int(done and not seen),
            death_before_either=int(not done and not gain and not seen),clear=int(done))
def grouped(rows,keys,metrics):
    groups=defaultdict(list)
    for r in rows:groups[tuple(r[k] for k in keys)].append(r)
    return [dict(zip(keys,vals),n=len(group),ancestors=len({v['id'] for v in group}),
            **{m:sum(v[m] for v in group) for m in metrics}) for vals,group in sorted(groups.items())]
def main():
    safe(True)
    register=obj(Z/'register.json.gz');pilot={anon(s) for s in register['pilot']}
    buckets=defaultdict(list)
    for b in csvfile('battles.csv'):buckets[b['id']].append(b)
    reference=obj(Z/'recount.json.gz')
    members={uid for uid,t,g,a,b,n in reference['hard'] if n}
    sub={i for i,j,g,a,b,n in reference['hard'] if a*b and n}
    assert sub==set(buckets)
    worlds=[];flat=[];deltas=[];trail=[];sources=[];menus=[]
    for g in histories():
        uid=g['id'];full=g['status'] in FULL
        w=fates(g,buckets.get(uid,[]),pilot);worlds.append(w)
        if full:
            for kind in ('standard','any_entry'):trail.extend(follow(g,kind))
        for h in g['changes']:
            deltas.append(dict(id=uid,status=g['status'],**h))
            if not full:continue
            for k,src in zip(h['add'],h['source']):
                j=AB.index(k)
                sources.append(dict(id=uid,target=k,source=src,op=h['action'],first=int(k in h['first']),
                       reacquire=int(k not in h['first'] and not h['before'][j]),duplicate=int(h['before'][j]>0),
                       copies=h['after'][j]-h['before'][j],paired=int(all(h['after']))))
        for v in g['offers']:
            row=dict(status=g['status'],**v,at_entry=int(entry(v)),hp_band=hpband(v['hp'],v['max']),half=half(v['act'],v['floor']))
            flat.append(row)
            if full:
                menus.append(dict(id=uid,target=v['target'],source=v['source'],entry=int(entry(v)),legal=v['legal'],
                    while_held=int(v['with_at']!=None),took_with=int(v['with_at']!=None and v['taken']),taken=v['taken'],
                    first=int(v['taken'] and not v['prior']),duplicate=int(v['taken'] and v['prior']),
                    no_score=int(v.get('scores')==None),prior=v['prior'],forced=int(not v['autonomous'])))
    assert {r['id'] for r in worlds}=={anon(s) for s in register['ordered']}
    assert sorted([r['id'],r['both_step']] for r in worlds if r['both_step']!=None)==sorted(reference['pairs'])
    assert len(flat)==len(menus)+sum(v['status'] not in FULL for v in flat)
    complete=[v for v in worlds if v['status'] in FULL]
    assert len(complete)==57595
    ready=[v for v in complete if v['both_step']!=None]
    def summary(group,subset):
        yes=lambda k:sum(bool(x[k]) for x in subset)
        return dict(group=group,n=len(subset),A_seen=yes('A_seen'),B_seen=yes('B_seen'),A_ever=yes('A_ever'),B_ever=yes('B_ever'),
            any_gain=sum(x['A_ever'] or x['B_ever'] for x in subset),both_seen=sum(x['A_seen']*x['B_seen'] for x in subset),
            both_ever=sum(x['A_ever']*x['B_ever'] for x in subset),different=yes('distinct'),same_exclusive=yes('same_exclusive'),
            same_shop=yes('same_shop'),quoted_sum_fits=yes('quoted_sum_fits'),missed_first=yes('missed_first'),
            refused_A=yes('refused_A'),refused_B=yes('refused_B'),inaccessible=yes('inaccessible'),lost_any=yes('lost_any'),
            paired=yes('order'),lost_pair=yes('lost_pair'),A2_hard=yes('hard_total'),hard_after=yes('hard_after'),
            held_on_entry=yes('hard_held'),in_B=sum(x['id'] in members for x in subset),coheld_B=yes('eligible_fights'),
            **{k:yes(k) for k in ('both_hand','both_legal','both_used','active','joint_start','gain','attacked','later_C')})
    fate=read(Z/'scale.json')['priority']
    fate.insert(fate.index('one_visible'),'repeat_only_side')
    counts=[summary(tag,[x for x in worlds if x['fate']==tag]) for tag in fate]
    counts.extend([summary('full',complete),summary('not_paired',[v for v in complete if not v['order']]),
        summary('A_intersect_B',[v for v in complete if v['id'] in members]),summary('pilot',[v for v in worlds if v['pilot']])])
    for key in ('A','B'):
        counts.append(summary(key+'_first',[v for v in complete if v['first_name']==AB['AB'.index(key)]]))
    assert sum(row['n'] for row in counts[:len(fate)])==len(worlds)
    print([(row['group'],row['n']) for row in counts],flush=True)
    print(counts[1],counts[len(fate)],flush=True)
    light('worlds',worlds);light('offers',flat);light('changes',deltas);light('landmarks',trail)
    table('fates.csv',counts)
    table('acquisition.csv',grouped(sources,['target','source','op'],['first','reacquire','duplicate','copies','paired']))
    table('sources.csv',grouped(menus,['target','source'],['entry','legal','while_held','took_with','taken','first','duplicate','no_score','prior','forced']))
    table('followup.csv',grouped(trail,['kind','first','taken'],['same','seen','legal','held_legal','gain','pair','dead_no_view','clear_no_view','death_before_either','clear']))
    order=[]
    for seq in ('A_B','B_A','together','all'):
        rs=[v for v in ready if seq=='all' or v['order']==seq]
        for name in ['all']+sorted(set(r['completion'] for r in rs)):
            group=[v for v in rs if name=='all' or v['completion']==name]
            fs=[v['both_floor'] for v in group]
            order.append(dict(order=seq,source=name,n=len(group),act1=sum(v['both_act']==1 for v in group),
                floor_min=min(fs),floor_med=median(fs),floor_max=max(fs),**{k:sum(bool(x[k]) for x in group) for k in
                ('passive_first','passive_last','lost_pair','hard_after','hard_held','eligible_fights','gain','later_C')}))
    table('order.csv',order)
    emit('population.json',dict(declared=register['declared'],assigned=register['assigned'],distinct=register['distinct'],
         split=register['counts'],hash=register['manifest'],pilot=sig(register['pilot']),pilot_repeated=reference['pilot'],
         train_counts=Counter(r['status'] for r in worlds),end=Counter(str(r['end_act'])+'_'+r['status'] for r in worlds),
         incomplete=Counter(r['uncertain'] or r['status'] for r in worlds if r['status'] not in FULL),
         full_offers=len(menus),full_deltas=len([d for d in deltas if d['status'] in FULL]),all_offers=len(flat),events=reference['events'],
         receipts=reference['totals'],totals=read(Z/MENU)['counts'],hard=Counter('C' if n else 'zero' for _,_,_,_,_,n in reference['hard']),
         paired_hard=Counter('C' if n else 'zero' for _,_,_,a,b,n in reference['hard'] if a*b)))
if __name__=='__main__':main()
