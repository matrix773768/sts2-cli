"""Ledger for checkout costs, competing options, grants, nonstandard sources, and post-combat recovery."""
from rp_tables import *
from menus import ix
from concurrent.futures import ProcessPoolExecutor
import gc
def setup():gc.disable()
def details(ref):
    chunk=fast(ref);tape=fast(chunk['source']);offers=[];count=Counter();origins=Counter();loss=[];joints=[]
    for g,r in zip(tape['rows'],chunk['rows']):
        if r['status'] not in FULL:continue
        uid=r['id'];x={q['i']:q for q in g['outside']};h=r['changes'];first=next((v['t'] for v in h if all(v['after'])),None)
        for v in h:
            if v['removed']:
                later=[w for w in h if w['t']>v['t'] and set(w['add'])&set(v['removed'])]
                f=next((e for e in reversed(g['fights']) if e[0]<=v['t']),None)
                loss.append(dict(id=uid,t=v['t'],action=v['action'],lost=v['removed'],prior_both=int(all(v['before'])),break_pair=int(all(v['before']) and not all(v['after'])),
                   event=x.get(v['t'],{}).get('event'),enemy=f[4] if v['action']=='combat' else None,
                   next_gain=later[0]['action'] if later else None,paired_again=int(any(all(w['after']) for w in later))))
        for v in r['offers']:
            t=v['t'];k=v['target'];src=v['source'];q=x[t]
            origins[src,v.get('real_room') or '-',v.get('battle',0),int(v['taken'])]+=1
            if src=='shop':
                costs=[];buys=[];exit=x[v['exit_step']]
                for i,price,gold,can,mate,flag in v['quotes']:
                    current=x[i];assert current['room']=='Shop'
                    held={z[0] for z in current['relics']};courier='TheCourier' in held;member='MembershipCard' in held
                    expected=price*(4 if courier else 1)//((5 if courier else 1)*(2 if member else 1))
                    count['cost_conflicts']+=int((gold>=expected)!=bool(can))
                    costs.append([i,int(courier),int(member),expected])
                    if can and gold<price:count['discount_unlock_views']+=1
                count['discount_item']+=int(any(a or b for _,a,b,_ in costs))
                count['discount_unlock_item']+=int(any(can and gold<price for _,price,gold,can,_,_ in v['quotes']))
                count['effective_price_changed']+=int(len({c[3] for c in costs})>1)
                for i,action,gold,post in v['buy_order']:
                    u=x[i];z=u['shop'];slot=ix(action)
                    if action.startswith('ShopBuyCard'):name=z['cards'][slot][0]['kind']
                    elif action.startswith('ShopBuyRelic'):name=z['relics'][slot][0]
                    elif action.startswith('ShopBuyPotion'):name=z['potions'][slot][0]
                    else:name=action
                    buys.append([i,name,gold,post])
                offers.append(dict(id=uid,t=t,slot=v['slot'],target=k,base=v['price'],sale=v['discount'],charges=costs,
                    exit_gold=exit['gold'],exit_hp=exit['hp'],exit_n=exit['n'],named_buys=buys,first_menu=q['menu'],
                    first_relics=q['shop']['relics'],first_potions=q['shop']['potions'],first_removal=q['shop']['removal_cost']))
            elif src=='face_reward':
                removed=any(k in z['removed'] and z['action']=='combat' and z['t']<t and (z['act'],z['floor'])==(q['act'],q['floor']) for z in h)
                count['explicit_return']+=int(removed);count['explicit_other']+=int(not removed)
                assert any('TakeReward { idx: '+str(j)+' }'==v['action'] and name.startswith('Card/'+k+'/') for j,name in x[v['choice']]['rewards'])
            elif src=='grant':
                count['grant_target']+=1
                assert q['bounds']==[1,1] and len(q['grant'])>1
        shops=[q for q in r['offers'] if q['source']=='shop']
        for a,b in product([z for z in shops if z['target']==A],[z for z in shops if z['target']==B]):
            if a['group']==b['group']:
                joints.append(dict(id=uid,open=a['visit']['open'],a_t=a['t'],b_t=b['t'],a_price=a['price'],b_price=b['price'],
                                  a_money=a['gold'],b_money=b['gold'],a_slot=a['slot'],b_slot=b['slot'],
                                  a_legal=a['legal'],b_legal=b['legal'],a_buy=a['taken'],b_buy=b['taken']))
    return offers,count,origins,loss,joints
def main():
    safe(True);stats=Counter();by=Counter();items=[];loss=[];joints=[]
    with ProcessPoolExecutor(4,initializer=setup) as p:
        for i,(sh,c,d,h,j) in enumerate(p.map(details,read(Z/MENU)['parts'])):
            stats.update(c);by.update(d);items.extend(sh);loss.extend(h);joints.extend(j)
            if i%25==0:print(i,stats,flush=True)
    print(stats,Counter((r['action'],r['enemy'],r['next_gain']) for r in loss),joints,flush=True)
    light('checkout',items);table('joint_shop.csv',joints);table('removed.csv',loss)
    table('origin.csv',[dict(source=s,room=t,battle=b,taken=k,n=n) for (s,t,b,k),n in sorted(by.items())])
    emit('supplement.json',stats)
if __name__=='__main__':
    main()
