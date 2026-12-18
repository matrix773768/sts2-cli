"""Read the binding before applying changes. Keep first exposure, first legal state, and final action distinct."""
from outer import *
import re
def ix(act):
    m=re.search(r'idx: (?:Some\()?(\d+)',act)
    return int(m[1]) if m else None
def short(c):return [c['kind'],c['level'],c['cost'],c['base_cost']]
def counts(deck):return tuple(sum(c[0]==k for c in deck) for k in AB)
def half(act,fl):return 'early' if fl<=(8 if act==1 else 24) else 'late'
def hpband(h,m):return 'low' if h*3<m else 'mid' if h*3<2*m else 'high'
def rival(choices,k):
    names={c[0] for c in choices}-{k}
    if names&set(AB):return 'partner'
    if names&{'Inflame','DemonFormCard','SetupStrikeCard','StampedeCard','FightMe'}:return 'growth'
    if names&{'PommelStrike','BattleTrance','Offering','ShrugItOff'}:return 'draw'
    return 'other'
PICK='PickCardReward'
BASIC=[f'PickCardReward {{ idx: Some({j}) }}' for j in range(3)]+['PickCardReward { idx: None }']
def kind(q):return q['menu'][q['raw']].split(' ')[0]
def taking(q,typ):return ix(q['menu'][q['raw']]) if kind(q)==typ else None
def legal(q,typ):return [ix(a) for j,a in enumerate(q['menu']) if a.startswith(typ+' ') and j!=q['mask']]
def collect(game,scores,counter):
    s=game['seed'];uid=anon(s);status=game['status'];out=[];changes=[];hard=[]
    prefix=dict(id=uid,status=status,uncertain=game.get('failure'),act=game.get('act'),floor=game.get('floor'))
    if 'failure' in game:return dict(**prefix,offers=[],changes=[],hard=[])
    deck=game['initial'];assert counts(deck)==(0,0)
    have=(0,0);ever=set()
    outside={q['i']:q for q in game['outside']};by=dict(game['changes']);enc={r[0]:r for r in game['fights']}
    prior=None;rooms={};store={};shop_visits={};special={};grants={};last_grant=None
    earlier={};op=defaultdict(int);first=None
    for i in sorted(outside.keys()|by.keys()|enc.keys()):
        q=outside.get(i);post=by.get(i,deck);after=counts(post) if i in by else have
        if i in enc:
            _,a,fl,g,enemy,boss,h=enc[i]
            rooms[a,fl]=g
            if a==2 and g in ('Elite','Boss'):hard.append([i,g,int(all(have)),*have])
        if q:act=q['act'];fl=q['floor'];room=q['room']
        else:act=a;fl=enc[i][2] if i in enc else fl;room=rooms.get((act,fl),'Combat')
        here=(act,fl);current=kind(q) if q else 'combat';match={};chosen={}
        if q:
            assert len(deck)==q['n'] and q['after'][3]==len(post)
            menu=q['menu'];raw=q['raw'];action=menu[raw];assert q['mask']!=raw
            counter['outside']+=1;counter['phase_'+q['phase']]+=1
            def emit(k,src,faces,group,can,dec,**extras):
                side=AB.index(k);own=have[side];mate=have[1-side]
                v=dict(id=uid,t=i,act=act,floor=fl,room=room,source=src,group=group,target=k,
                    hp=q['hp'],max=q['max'],gold=q['gold'],size=len(deck),own=own,mate=mate,
                    prior=int(k in ever),faces=faces,legal=0,first_legal=None,legal_own=None,legal_mate=None,
                    with_at=None,choice=None,selected=0,taken=0,action=None,chosen=None,own_end=None,mate_end=None,
                    decision_mate=None,autonomous=int(dec),**extras)
                out.append(v)
                return v
            def see(v,can):
                side=AB.index(v['target'])
                if can:
                    v['legal']=1
                    if v['first_legal']==None:
                        v.update(first_legal=i,legal_mate=have[1-side],legal_own=have[side],legal_gold=q['gold'])
                    if not have[side] and have[1-side] and v['with_at']==None:v['with_at']=i
            def finish(v,sel,cname):
                k=v['target'];side=AB.index(k)
                v.update(choice=i,selected=int(sel),taken=int(sel and after[side]>have[side]),action=action,
                         chosen=cname,own_end=after[side],mate_end=after[1-side],decision_mate=have[1-side])
                if sel:
                    chosen[k]=v
                    if v['taken']:match[k]=v
            if 'cards' in q:
                cards=q['cards'];ids=legal(q,PICK);proj=q.get('projection');skip=None in ids
                pick=taking(q,PICK);bundle=q['bundles']
                pickable={j for j in ids if j!=None};pure=menu==BASIC and q['mask']==None
                prev=prior and prior['act']==act and prior['floor']==fl and prior['after'][4]=='CardReward' and prior['i']==i-1
                opened=bool(prev and kind(prior)=='TakeReward' and dict(prior.get('rewards',[])).get(taking(prior,'TakeReward'))=='CardPick')
                battle=bool(opened and here in rooms)
                ordinary=bundle==None and len(cards)==3 and ids==[0,1,2,None] and proj!=None
                if ordinary:
                    pos=[j for j,name in enumerate(menu) if name.startswith(PICK)]
                    ordinary=all(len(proj[j][0])==int(x!=None) and (x==None or proj[j][0][0][0]==cards[x][0]) for j,x in zip(pos,ids))
                src='standard' if ordinary and pure and battle else 'aux' if ordinary and battle else 'unprojected' if not proj else 'bundle' if bundle else 'special_pick'
                counter['menu_'+src]+=1
                if not projected(q):counter['no_projection']+=1
                if not battle:counter['not_battle']+=1
                if current!=PICK:counter['aux_action']+=1
                if ordinary and current==PICK:
                    addition,plus=proj[raw]
                    if deck+addition!=post or q['after'][2]!=q['gold']+plus:counter['projection_diff_'+src]+=1
                faces=[[n,int(u)] for n,u in cards]
                if bundle:faces=[[k,0] for b in bundle for k in b]
                names=set(c[0] for c in faces)
                for k in AB:
                    if k not in names:continue
                    kt=[j for j,l in enumerate(bundle) if k in l] if bundle else [j for j,c in enumerate(cards) if c[0]==k]
                    can=bool(set(kt)&pickable);dec=skip or bool(pickable-set(kt))
                    if current!=PICK and q['after'][4]=='CardReward':
                        counter['deferred_screen']+=1;continue
                    vals=None;gap=None
                    if (s,i) in scores:
                        physical,vals,win=scores[s,i];assert win==raw
                        target_values=[v for j,v in zip(physical,vals) if ix(menu[j]) in kt]
                        if target_values:gap=max(vals)-max(target_values)
                    if src=='standard':assert vals!=None
                    group=f'r{i}'
                    v=emit(k,src,faces,group,can,dec,real_room=rooms.get(here),battle=int(battle),
                        rival=rival(faces,k),skip=int(skip),projected=int(bool(proj)),score_gap=gap,scores=vals,
                        projected_cards=[proj[j][0] for j,name in enumerate(menu) if proj and name.startswith(PICK) and ix(name) in kt],
                        bundle=bundle,ench=q['ench'])
                    see(v,can)
                    winner='skip' if current==PICK and pick==None else (str(bundle[pick]) if bundle else cards[pick][0]) if pick!=None else current
                    finish(v,pick in kt,winner)
            if q.get('shop'):
                shop=q['shop'];goods=shop['cards'];buy=taking(q,'ShopBuyCard')
                listed=legal(q,'ShopBuyCard');faces=[short(c)+[cost,sale] if c else None for c,cost,sale in goods]
                visit=shop_visits.setdefault(here,dict(open=i,buys=[],last=None,exit=None))
                if visit['last']==None:counter['visits']+=1
                visit['last']=i
                if current=='LeaveShop':visit['exit']=i
                for slot,(c,price,sale) in enumerate(goods):
                    key=here,slot
                    if not c or c['kind'] not in AB or price>=999999:
                        store.pop(key,None);continue
                    k=c['kind'];can=slot in listed
                    if key not in store or store[key]['target']!=k:
                        v=emit(k,'shop',faces,f's{visit["open"]}',can,True,slot=slot,price=price,discount=int(sale),
                               visit=visit,quotes=[],purchase_order=None)
                        store[key]=v
                    v=store[key];see(v,can)
                    v['quotes'].append([i,price,q['gold'],int(can),have[1-AB.index(k)],int(sale)])
                    if buy==slot:
                        assert can;finish(v,True,k);v['purchase_order']=len(visit['buys'])+1
                        store.pop(key)
                    elif current=='LeaveShop':finish(v,False,'leave')
                    else:finish(v,False,'left_inventory')
                if current.startswith('ShopBuy') or current=='ShopRemoveCard':visit['buys'].append([i,action,q['gold'],q['after'][2]])
            if 'rewards' in q:
                gifts={j:name.split('/')[1] for j,name in q['rewards'] if name.startswith('Card/')}
                can_take=legal(q,'TakeReward');take=taking(q,'TakeReward');skip=taking(q,'SkipReward')
                for k in AB:
                    ix0={j for j,h in gifts.items() if h==k}
                    if not ix0:continue
                    key=here,k
                    if key not in special:
                        special[key]=emit(k,'face_reward',q['rewards'],f'f{i}',True,True)
                    v=special[key];see(v,bool(ix0&set(can_take)))
                    finish(v,take in ix0,k if take in ix0 else 'leave' if current=='ProceedRewards' or skip in ix0 else current)
                    if take in ix0 or skip in ix0 or current=='ProceedRewards':special.pop(key)
            if q.get('grant'):
                faces=list(map(short,q['grant']));pick=taking(q,'GrantDeckCard');idx=legal(q,'GrantDeckCard')
                if not last_grant or last_grant[0]!=here or last_grant[1]<=q['bounds'][1]:
                    grants={};gid=f'g{i}';counter['grant_groups']+=1
                last_grant=here,q['bounds'][1]
                for k in AB:
                    slots={j for j,c in enumerate(faces) if c[0]==k}
                    if not slots:continue
                    if k not in grants:grants[k]=emit(k,'grant',faces,gid,True,len(idx)>len(slots) or q['bounds'][0]==0,bounds=q['bounds'])
                    v=grants[k];see(v,bool(set(idx)&slots))
                    if not v['selected']:finish(v,pick in slots,faces[pick][0] if pick!=None else current)
            else:last_grant=None
            if q.get('event'):
                counter['event_views']+=1
                for o in q['options']:
                    if re.search(r'rupture|inferno|狱火|撕裂',str(o),re.I):counter['event_named_text']+=1
            prior=q
        if have!=after:
            add=[k for j,k in enumerate(AB) if after[j]>have[j]]
            first_add=[k for k in add if k not in ever]
            src=[match[k]['source'] if k in match else ('transform' if 'Transform' in current else 'indirect') for k in add]
            changes.append(dict(t=i,act=act,floor=fl,room=room,before=have,after=after,add=add,first=first_add,
                removed=[k for j,k in enumerate(AB) if after[j]<have[j]],source=src,action=current,
                post_cards=[c for c in post if c[0] in AB]))
            ever.update(add)
        deck=post;have=after
    for q in out:
        if q['choice']==None:counter['no_choice']+=1
        if q['selected'] and not q['taken']:counter['no_delta_'+q['source']]+=1
        if q['source']=='shop':
            q['exit_step']=q['visit']['exit'];q['buy_order']=q['visit']['buys']
            if q['exit_step']==None:counter['no_exit']+=1
    return dict(**prefix,offers=out,hard=hard,changes=changes)
def projected(q):return q.get('projection')!=None
