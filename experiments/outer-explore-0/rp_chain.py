"""A causal trace here means native dispatch ancestry, not causal benefit."""
from outer import *
from rp_mechanism import labels
def decode(text):
    k,n,h,t,a,b,g=text.split(':')
    return dict(tag=k,n=int(n),hp=int(h),turn=int(t),a=int(a),b=int(b),str=int(g))
def audit(z,s,ref):
    rs=z['rows'];hand=set();legal=set();actions=[];attacks=[];order=[];tv=defaultdict(set)
    key=anon(s);bid=sig(['OE0-fight',s,z['meta']['start']])[:16]
    same=can_pay=False;fired=False
    for i,row in enumerate(rs):
        h,l,chosen=labels(row);hand.update(h);legal.update(l);tv[row['turn']].update(l)
        if chosen in AB:actions.append([i,row['turn'],chosen])
        slots={p for m,p in row['cards']};names=[row['hand'][p] for p in slots]
        if set(AB)<=l:
            same=True
            costs=[min(x[3] for x in names if x[0]==k) for k in AB]
            can_pay|=min(costs)>=0 and sum(costs)<=row['energy']
        if any(x[2]=='Attack' for x in names):
            slot=dict(row['cards']).get(row['raw'])
            attacks.append((i,dict(row['power']).get('Strength',0),slot!=None and row['hand'][slot][2]=='Attack'))
    played={k for _,_,k in actions};manual=set(AB)<=played
    ces=[(t,e.split(':')) for t,es in z['card_events'] for e in es]
    auto=any(e[0]=='play' and e[1] in AB and e[3]=='1' for _,e in ces)
    gen=any(e[0]=='generated' and e[1] in AB for _,e in ces)
    ticks=[];joint=False;post=False;live=False;other=0;potential=0;gains=0
    for row in rs:
        p=dict(row['power']);live|=p.get('Rupture',0)>0 and p.get('Inferno',0)>0
    for t,es in z['events']:
        within=False
        for j,txt in enumerate(es):
            v=decode(txt);kind=v['tag'];active=v['a']>0 and v['b']>0
            live|=active
            if kind=='start' and active:joint=True
            if kind=='self' and not within:other+=1
            if kind=='inferno' and active:potential+=1
            if kind=='begin':
                assert not within and v['n']==1 and v['b']>0
                within=True;start=v;inner=[];stamp=j
            elif kind=='end':
                assert within;within=False
                if start['a']<=0:continue
                assert joint
                types=[a['tag'] for a in inner]
                assert types in ([],['self','rupture','gain']),types
                proof=dict(battle=bid,step=t,turn=start['turn'],position=stamp,before=start['hp'],after=v['hp'],
                     rupture=start['a'],inferno=start['b'],strength=start['str'],new_strength=v['str'],chain=types)
                if inner:
                    loss,x,y=inner
                    assert loss['n']>0 and start['hp']-loss['hp']==loss['n'] and x['n']==start['a']==y['n']
                    assert x['str']==start['str'] and y['str']-x['str']==x['n'] and v['str']==y['str']
                    gains+=1;fired=True
                    possible=[u for u in attacks if u[0]>t and u[1]>=y['str']]
                    later=any(k>t or k==t and pos>j for k,ee in z['events'] for pos,ex in enumerate(ee) if ex.startswith('C:'))
                    proof.update(loss=loss['n'],delta=y['n'],attack=bool(possible),played=any(u[2] for u in possible),next_C=later)
                    post|=later
                else:proof.update(loss=0,delta=0,attack=False,played=False,next_C=False)
                ticks.append(proof)
            elif within:inner.append(v)
        assert not within
    assert gains<=potential
    joint_legal=any(set(AB)<=ks for ks in tv.values())
    facts=dict(id=key,battle=bid,room=z['meta']['g'],enemy=z['meta']['enc'],step=z['meta']['start'],
            both_hand=set(AB)<=hand,both_legal=set(AB)<=legal,same_turn=joint_legal,same_step=same,
            current_cost_fits=can_pay,both_used=manual,A_play=A in played,B_play=B in played,
            first=actions[0][2] if actions else None,order=actions,active=live,joint_start=joint,
            inferno_loss=any(t['loss']>0 for t in ticks),gain=fired,attack=any(t['attack'] for t in ticks),
            attacked=any(t['played'] for t in ticks),later_C=post,cross_both=any(t['attack'] and t['next_C'] for t in ticks),
            opportunities=potential,triggers=gains,no_loss=sum(t['loss']==0 for t in ticks),other_self=other,auto=auto,generated=gen,
            no_next_turn=manual and not joint,final_turn=bool(manual and max(t for i,t,k in actions)==rs[-1]['turn']),
            hash=ref['sha256'])
    return facts,ticks
def main():
    safe();trace=[];results=[];lookup={};groups=[]
    for ref in read(Z/'combat.json')['refs']:
        q=fast(ref)
        for r in q['all']:
            if B not in r['pairs']:continue
            v=q['active'][str(r['j'])]
            row,es=audit(v,r['seed'],ref)
            results.append(row);trace.extend(es);lookup[row['battle']]=dict(ref=ref,j=r['j'])
    for tag in ('carried','both_hand','both_legal','same_turn','same_step','current_cost_fits','A_play','B_play',
                'both_used','active','joint_start','inferno_loss','gain','attack','attacked','later_C','cross_both',
                'auto','generated','no_next_turn','final_turn','other_self','no_loss'):
        for group in ('all','both_used','legal_not_both','others'):
            sel=[r for r in results if (group=='all' or (group=='both_used' and r['both_used'])
                   or (group=='legal_not_both' and r['both_legal'] and not r['both_used']) or (group=='others' and not r['both_legal']))]
            ids=[r['id'] for r in sel if tag=='carried' or r[tag]]
            groups.append(dict(group=group,measure=tag,n=len(sel),worlds=len(set(r['id'] for r in sel)),fights=len(ids),ancestors=len(set(ids))))
    assert [v['fights'] for v in groups if v['group']=='all' and v['measure'] in ('carried','both_hand','both_legal','both_used')]==[246,190,180,55]
    table('battles.csv',results);table('triggers.csv',trace);table('combat.csv',groups)
    print([(v['measure'],v['fights'],v['ancestors']) for v in groups if v['group']=='all'])
    print(put(Z/'chain.json',dict(index=lookup,source=pin(Z/'combat.json'),ticks=len(trace))))
if __name__=='__main__':main()
