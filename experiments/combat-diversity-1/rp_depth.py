"""Break down battle-level bottlenecks without multiplying opportunity and battle proportions."""
from reports import *
def diagnose(label,tag,ready):
    paired=[r for r in ready if r['metrics'][tag]['pair']]
    stats=Counter()
    for r in paired:
        m=r['metrics'][tag];s=m['loss']
        stats['assigned_pair']+=1;stats[s]+=1
        if not m['both_legal'] and r['turns']<=2:stats['early_no_dual_legal']+=1
        if not m['both_hand'] and not m['both_draw']:stats['not_both_seen_or_drawn']+=1
        if m['both_legal'] and not m['both_manual']:stats['legal_not_played']+=1
        if m['both_manual'] and not m['both_permanent']:stats['played_not_both_permanent']+=1
        if m['strict'] and not m['both_permanent']:stats['effect_without_both_permanent_manual']+=1
        if m['strict'] and not m['hit']:
            stats['no_post_win' if r['win'] else 'no_post_death']+=1
            if m['prior_end']:stats['prior_ends_win' if r['win'] else 'prior_ends_death']+=1
        if s=='not_both_played':stats['unused_'+m['unused']]+=1
        if s=='both_used_no_link' and m['broad_effect']:stats['other_effect']+=1
        names=set(sum(r['pairs'][tag],[]))
        opp=[o for o in r['opps'] if o['card'] in names and tag in o['tags']]
        if any(o['dual'] for o in opp):stats['any_dual']+=1
        elif m['hit']:stats['hit_without_dual']+=1
        if m['hit'] and any(o['status']=='actor_only' and o['used'] for o in opp):stats['hit_with_actor']+=1
        if m['hit'] and not m['visible']:stats['not_visible']+=1
    names=['assigned_pair','early_no_dual_legal','not_both_seen_or_drawn','legal_not_played','played_not_both_permanent',
           'effect_without_both_permanent_manual','no_post_win','no_post_death','prior_ends_win','prior_ends_death',
           'other_effect','any_dual','hit_without_dual','hit_with_actor','not_visible']
    return dict(panel=label,tag=tag,**{k:stats[k] for k in names})
def main():
    safe(True);data=read_summary();panels=splitpanels(data)
    diag=[];survival=[];signals=[];pair_overlap=[]
    for label,(seq,_) in panels.items():
        good=[r for r in seq if r['status']=='FULL']
        for tag in FOCUS:diag.append(diagnose(label,tag,good))
        slices={'all':good,'no_tag':[x for x in good if not any(x['metrics'][k]['carry'] for k in rules())],
                'no_pair':[x for x in good if not any(x['metrics'][k]['pair'] for k in rules())],
                'no_focus':[x for x in good if not any(x['metrics'][k]['carry'] for k in FOCUS)],
                'no_effect':[x for x in good if not x['metrics']['union']['broad_effect']]}
        for k,q in slices.items():
            survival.append(dict(panel=label,subset=k,n=len(q),wins=sum(x['win'] for x in q),death=sum(1-x['win'] for x in q),
                C=sum(x['C'] for x in q),zero=sum(not x['C'] for x in q),turns=sum(x['turns'] for x in q),
                steps=sum(x['steps'] for x in q),end_HP=sum(x['hp'] for x in q),early=sum(x['turns']<=2 for x in q)))
        for tag in FOCUS:
            c=Counter()
            for r in good:
                u=set()
                for e in r['events']:
                    if e['tag']!=tag:continue
                    for source in e['source'].split('|'):
                        key=(source,e['use'],e['state'])
                        u.add((*key,'observed'))
                        if e['post']:u.add((*key,'post'))
                c.update(u)
            for a,b,k in sorted(set(t[:3] for t in c)):
                signals.append(dict(panel=label,tag=tag,giver=a,receiver=b,grade=k,battles=c[a,b,k,'observed'],post=c[a,b,k,'post']))
    for tag in FOCUS:
        names=['B_'+a+'-'+tag for a in ('natural','open')]
        sets=[set(tuple(p) for x in panels[n][0] if x['status']=='FULL' for p in x['pairs'][tag]) for n in names]
        pair_overlap.append(dict(tag=tag,natural=len(sets[0]),open=len(sets[1]),common=len(set.intersection(*sets)),
            only_natural=sorted(sets[0]-sets[1]),only_open=sorted(sets[1]-sets[0])))
    table('diagnosis.csv',diag);table('controls.csv',survival);table('links.csv',signals)
    emit('pair_mix.json',pair_overlap)
    print(len(diag),len(signals),pair_overlap,flush=True)
if __name__=='__main__':main()
