"""Additional descriptive results plus independent cold replay of all panels."""
from review import *
from rp_tables import histories,FULL
import numpy as np
def effects():
    # Act-adjusted contrast with the observed distribution of the held arm.
    counts=Counter();hits=Counter();first=set();freq=Counter();stages=Counter();brief=[];q_seen=set()
    for g in histories():
        if g['status'] not in FULL:continue
        uid=g['id']
        for q in g['offers']:
            if q['source']!='standard' or q['own']:continue
            k=q['target'];m=int(bool(q['mate']));a=q['act']
            if (uid,k) not in first:
                counts[k,a,m,q['taken']]+=1;first.add((uid,k))
            if m and (uid,k) not in q_seen:
                q_seen.add((uid,k));hits[k,a,q['taken']]+=1
                if not q['taken']:
                    stages[k,a,q['chosen']=='skip']+=1
                    brief.append(dict(id=uid,step=q['t'],target=k,act=a,hp=q['hp'],floor=q['floor'],competitor=q['chosen'],
                           gap=q['score_gap'],prior=q['prior'],room=q['real_room']))
    groups=[]
    for k in AB:
        c=np.array([[[counts[k,a,m,x] for x in (0,1)] for m in (0,1)] for a in (1,2)])
        for row in rows('condition.csv'):
            if row['target']==k and row['scope']=='primary':
                assert c[:,1,:].sum()==int(row['yes_n']) and c[:,0,:].sum()==int(row['no_n'])
        def est(v):
            n=v.sum(axis=-1)
            p=v[...,1]/n;w=n[...,1]/n[...,1].sum(axis=-1,keepdims=True)
            return np.sum(w*(p[...,1]-p[...,0]),axis=-1)*100
        v=np.random.default_rng(26121840).multinomial(c.sum(),c.flatten()/c.sum(),size=10000).reshape(-1,2,2,2)
        v=v[(v.sum(axis=-1)>0).all(axis=(1,2))];lo,hi=np.quantile(est(v),[.025,.975])
        groups.append(dict(target=k,diff_pp=est(c),low=lo,high=hi,bootstrap=len(v),cells=c.tolist(),
            declined=sum(r['target']==k for r in brief),first_with_by_act=[[hits[k,a,x] for x in (0,1)] for a in (1,2)]))
    table('by_act.csv',groups)
    table('declines.csv',brief)
    print(groups,flush=True)
def missing():
    p=read(OUT/'population.json');c=read(OUT/'field_counts.json');b=read(OUT/'resolution.json')
    records=[]
    def add(key,base,gap,note):
        records.append(dict(field=key,base=base,missing=gap,missing_pct=100*gap/base,detail=note))
    add('train_full',57613,18,'13 prefix only, 5 no recovered tape')
    add('train_any_prefix',57613,5,'Four missing planned C, one other execution issue')
    add('replayed_full_end',57595,0,'Check old action fingerprint, terminal deck, resources and rooms')
    add('without_embedded_issue',57595,len({r['id'] for r in rows('legacy_issues.csv')}),'ConditionalPublicMismatch inside historical FULL parents, retained separately')
    add('outer_binding',p['totals']['outside'],0,'Full plus certified prefixes')
    add('card_menu_projection',p['totals']['phase_CardReward'],p['totals']['no_projection'],'All reward screens including prefixes')
    add('pure_standard',p['totals']['phase_CardReward'],p['totals']['phase_CardReward']-p['totals']['menu_standard'],'Nonstandard or outside combat or aux; no exclusion from visibility')
    add('full_offer_pre_post',c['full'],0,'Includes private post-action join, not accessible to scorer')
    add('full_card_targets_BXL',c['reward'],c['reward_lack_scores'],'Bundle or unsupported projection')
    add('full_standard_BXL',c['strict'],c['strict_lack_scores'],'Per target not per menu')
    add('full_loot_grant_shop_BXL',c['full']-c['reward'],c['full']-c['reward'],'No standard scoring assumption outside CardReward')
    add('full_shop_quote_and_exit',c['source_shop'],0,'Native cost formula and legality, intermediate panels separate')
    add('full_shop_action_name',b['stats']['paid'],0,'Gross and net differ with on-add gold')
    add('full_definite_power_from_event',1069,1069,'Study gives a random Power, exact identity unavailable before choice')
    add('full_exact_target_before_boss_effect',b['stats']['boss_relic_add'],b['stats']['boss_relic_add'],'No advance card label assumed')
    add('active_battle_windows',246,0,'All hand, action, turn, HP and strength observations')
    add('gain_check',111,0,'Native self, Rupture dispatch, strength delta and end boundary')
    add('key_overlap',63096,0,'Same parent, absolute entry, room, carry state and positive C')
    table('fields.csv',records)
def main():
    safe(True)
    recap=full()
    print(recap,flush=True)
    samples=[example(*q) for q in EXAMPLES]
    assert samples[0]['selected']=='PickCardReward { idx: None }'
    assert samples[1]['windows'] and samples[2]['windows'] and not samples[3]['played']
    emit('examples.json',samples)
    effects();missing()
    emit('review.json',recap)
if __name__=='__main__':main()
