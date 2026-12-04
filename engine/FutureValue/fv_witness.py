"""Auditable public probability and mechanism examples. No example is a training objective."""

import itertools
import math
from collections import Counter

from fv_contract import ASSET, OUT, RAW, REPO, bindings, read, write
from fv_data import unpack
from fv_diagnose import parallel
from fv_runtime import p


def miss(n,k,t):
    if k>n-t:return 0.
    return math.comb(n-k,t)/math.comb(n,t)


def proof_probabilities():
    count=0
    for n in range(1,7):
        for m in range(1,5):
            for x,y in itertools.product(range(n+1),range(m+1)):
                for a,b in itertools.product(range(n+1),range(m+1)):
                    u=math.comb(n,a);v=math.comb(m,b)
                    left=sum(all(i>=x for i in d) for d in itertools.combinations(range(n),a))
                    right=sum(all(i>=y for i in d) for d in itertools.combinations(range(m),b))
                    assert math.isclose(1-miss(n,x,a)*miss(m,y,b),1-left*right/(u*v),abs_tol=1e-12)
                    count+=1
    return count


def provenance(refs):
    proof=ASSET/read(OUT/'protocol.json')['frozen']['proof_engine']['path']
    qs=[dict(seed=x['world'],native_tape=x['physical']) for x in refs]
    results=parallel(lambda chunk:p.wire.simulate(chunk,proof),qs,8)
    for ex,w in zip(refs,results,strict=True):
        actors=[]
        at=ex['step']
        for i,(step,_,r,action,view) in enumerate(w['obs']):
            if at-step>16:continue
            row=next(x for x in view['legal'] if x[0]==action)
            if row[1]>=0:
                c=view['board']['hand'][row[1]]
                actors.append(dict(step=step,kind=c['kind'],round=r,targets=row[2]))
                if c['kind']=='Headbutt' and i+1<len(w['obs']):
                    later=w['obs'][i+1]
                    before=view['board']['top']
                    after=later[4]['board']['top']
                    pinned=ex['group']['card']
                    if later[0]==step+1 and pinned not in before and pinned in after:
                        ex['headbutt_transition']=dict(step=step,next_step=later[0],before=before,after=after)
        ex['last_visible_plays']=actors
    return refs


def run():
    examples={}
    potentials=[]
    counts=Counter()
    shape=read(OUT/'inventory-dev-all.json')['index']['path']
    inventory=read(ASSET/shape)
    for ref in inventory['blocks']:
        source=read(ASSET/ref['source']['path'])
        evaluated=read(ASSET/ref['artifact']['path'])
        for w,side in zip(source,evaluated['worlds'],strict=True):
            for f,cs in zip(w['settled'],side['battles'],strict=True):
                for (step,raw),packet in zip(f['cs'],cs,strict=True):
                    board=unpack(raw,w['cards'])|packet.get('_base_update',{})
                    example=dict(world=w['world'],floor=f['floor'],step=step,encounter=f['enc'],board=board,
                                 packet=packet,physical=w['tape'][:step+1])
                    if packet.get('shuffle',[0,0])[1]:examples.setdefault('reshuffle_probability',example)
                    if packet.get('missing'):examples.setdefault('missing_setup',example)
                    for g in packet['groups']:
                        card=g['card']
                        expected=1. if g['top']+g['retained']+g['bottom'] else 1-miss(packet['bag'][0],g['middle'],packet['bag'][1])*miss(packet['shuffle'][0],g['discard'],packet['shuffle'][1])
                        assert math.isclose(expected,g['prob'],abs_tol=1e-12)
                        counts['group_probability_checks']+=1
                        if g['top'] and card['block']>0:
                            v=dict(example,group=g)
                            examples.setdefault('pinned_defense',v)
                            if any(e['attack'] and e['attack'][0]>=8 for e in board['enemies']):
                                potentials.append(v)
                        if g['legal'] and g['legal']>1 and len(g['actions'])>1:
                            examples.setdefault('exclusive_targets',dict(example,group=g))
                        if g.get('legal') and len(g['actions'])<g['legal']:
                            examples.setdefault('untried_targets',dict(example,group=g))
                        for action in g['actions']:
                            delta=action['effect']
                            x=dict(example,group=g,action=action)
                            if not delta:
                                examples.setdefault(action['missing'],x)
                                continue
                            if any(e['alive_change']<0 for e in delta['enemies']):
                                examples.setdefault('lethal_effect',x)
                            if sum(e['hp']<0 or e['block']<0 for e in delta['enemies'])>1:
                                examples.setdefault('shared_aoe',x)
                            start=packet['setup']
                            if 'Strength' in dict(start['powers']) and action['target'] is not None and any(e['hp']<0 for e in delta['enemies']):
                                examples.setdefault('strength_condition',x)
                            if any('Vulnerable' in dict(e['powers']) for e in start['enemies']) and any(e['hp']<0 for e in delta['enemies']):
                                examples.setdefault('vulnerable_condition',x)
                            check_arithmetic(board,start,card,delta,action,x,counts,examples)
    # Match a natural top-pin example to its preceding revealed card use when present.
    for ex in provenance(potentials[:40]):
        if 'headbutt_transition' in ex:
            examples['headbutt_pinned_defense']=ex;break
    assert 'headbutt_pinned_defense' in examples
    counts['probability_exhaustive_examples']=proof_probabilities()
    artifact=RAW/'mechanism-witnesses.json.gz'
    write(artifact,examples)
    write(OUT/'mechanism-witnesses.json',dict(raw=bindings(artifact),counts=dict(counts),roles=sorted(examples),source='archived dev-only'))


def check_arithmetic(board,start,card,delta,action,witness,counts,examples):
    value=dict(start['powers'])
    # Conservative public fixtures: no card modifiers or damage/block-triggering relics in the test.
    if card['enchantments'] or card['affliction']!='None' or card['replay']>1:
        return
    neutral={'BurningBlood','Kaleidoscope','WingedBoots','FishingRod','NeowsTorment','ScrollBoxes','LeadPaperweight','BoomingConch',
             'OldCoin','Pear','Mango','Strawberry','GoldenPearl','PotionBelt'}
    if any(k not in neutral for k,_ in board['relics']):return
    if card['kind']=='DefendIronclad' and not set(value)-{'Strength','Dexterity','Vulnerable','Weak','Frail'}:
        expected=max(0,card['block']+value.get('Dexterity',0))
        if value.get('Frail',0)>0:expected=expected*3//4
        counts['simple_defend_checks']+=1
        assert delta['player'][1]==expected,(witness['world'],witness['step'],expected,delta)
        examples.setdefault('checked_defend_formula',dict(witness,expected_delta=expected))
    if card['kind']=='StrikeIronclad' and not set(value)-{'Strength','Dexterity','Frail'} and action['target'] is not None:
        slot=action['target'];e=start['enemies'][slot]
        if set(dict(e['powers']))-{'Vulnerable','Weak','Frail','Strength'}:return
        damage=max(0,card['damage']+value.get('Strength',0))
        susceptible=dict(e['powers']).get('Vulnerable',0)>0
        if susceptible:damage=damage*3//2
        expected=-min(e['hp'],max(0,damage-e['block']))
        counts['simple_strike_checks']+=1
        change=next(x for x in delta['enemies'] if x['slot']==slot)
        assert change['hp']==expected,(witness['world'],witness['step'],expected,change)
        if expected and change['remaining_hp']==0:
            examples.setdefault('checked_strike_lethal_formula',dict(witness,expected_delta=expected))
        elif expected:
            examples.setdefault('checked_strike_survivor_formula',dict(witness,expected_delta=expected))
        if susceptible or value.get('Strength',0):
            examples.setdefault('checked_conditioned_strike_formula',dict(witness,expected_delta=expected))
