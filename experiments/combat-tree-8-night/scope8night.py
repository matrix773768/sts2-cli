"""Only actual dynamic evidence. Presence in the deck or unchanged equipment is catalogued separately."""
from collections import Counter
import re
def card(x):return x['kind']+'+'*x['level']
def live(frames):
    first=frames[0];b=first['board']
    static=dict(cards=sorted(set(map(card,first['deck']))),potions=list(b['potions']),relics=sorted(dict(b['relics'])),
        foes=[e['kind'].split('"')[1]if '"'in e['kind']else e['kind']for e in b['enemies']])
    count=Counter();timeline=[];start=b['turn']
    def emit(type_,id_,delta=1):count[type_+'/'+str(id_)]+=delta
    for prev,after in zip(frames,frames[1:]):
        x=prev['board'];j=after['index'];name=prev['detail'][j]
        if name.startswith('PlayCard'):
            idx=int(re.search(r'hand_idx: (\d+)',name).group(1));c=x['hand'][idx]
            emit('played',card(c))
            for e,a in c['enchantments']:emit('enchant_play',e)
            if c['affliction']!='None':emit('affliction_play',c['affliction'])
        if name.startswith(('DrinkPotion','DiscardPotion')):
            slot=int(re.search(r'potion_slot: (\d+)',name).group(1))
            emit('drink'if name.startswith('Drink')else'discard',x['potions'][slot])
        if x['choice']:emit('choice',x['choice']['kind'])
        for hp,n in after['paid']:
            if n>hp:emit('health','gain')
            if n<hp:emit('health','loss')
        attack=sum((e['attack']or[0,0])[0]*(e['attack']or[0,0])[1]for e in x['enemies']if e['hp']>0)
        if name=='EndTurn':
            if attack:emit('window','intent')
            if attack>=16:emit('window','heavy')
            timeline.append([x['turn'],attack,x['block'],x['hp'],sum(max(0,h-n)for h,n in after['paid'])])
        if 'board'not in after:continue
        y=after['board'];start=max(start,y['turn'])
        for zone in ('hand','discard','exhaust','play','top','bottom'):
            if not x[zone]and y[zone]:emit('zone',zone)
        if len(y['hand'])>len(x['hand'])-int(name.startswith('PlayCard'))and x['turn']==y['turn']:emit('window','hand_change')
        if len(y['enemies'])!=len(x['enemies']):emit('window','roster_change')
        for k,v in y['relics']:
            if k in dict(x['relics'])and dict(x['relics'])[k]!=v:emit('counter',k)
        for k,v in y['powers']:
            if dict(x['powers']).get(k)!=v:emit('hero_change',k)
        for a,b in zip(x['enemies'],y['enemies']):
            if a['kind']!=b['kind']:emit('window','enemy_change')
            elif a['intent']!=b['intent']:emit('intent_change',b['kind'])
            if a['hp']>0>=b['hp']:emit('window','slot_zero')
            for k,v in b['powers']:
                if dict(a['powers']).get(k)!=v:emit('foe_change',k)
    return dict(static=static,events=count,timeline=timeline,maxturn=start)
