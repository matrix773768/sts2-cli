"""Can an early, inventory-changing opportunity be missed even if an ordinary path exists?"""
from horizon7 import Wave
def params(name):
    parts=name.split('_')
    if parts[0]=='A':
        _,kind,cap,seed=parts
        assert kind in ('control','access','reserve','rank','hand')
        return dict(design='entry',extra=kind,policy=0,boost=2,abstain=0,roll=6,restore=2,order='cash',
            limit=int(cap),weight=.6,confirm=0,depth=0,all=True,key=613473110+int(seed)*18000009281)
    from balance7 import params
    return params(name)
def dispatch(q,cfg,plan,lane):
    if cfg['design']=='entry':return Access(q,cfg,plan,lane)
    from balance7 import dispatch
    return dispatch(q,cfg,plan,lane)

def extend(q,offer,kind):
    if kind=='control':return offer
    unseen=[u for u in q['prefixes']if u.get('event')and not u['prefix']and
           u['binding']['kind']in ('card','potion')and [u['reveal_action']]not in offer['words']]
    def order(u):
        return (0 if u['binding']['kind']=='potion'else 1 if u['event']=='unknown_draw'else 2,
                q['ranked'].index(u['reveal_action'])if u['reveal_action']in q['ranked'] else 1000)
    unseen.sort(key=order)
    pick=[u['reveal_action']for u in unseen]
    if kind=='reserve':
        pick=[u['reveal_action']for u in unseen if u['binding']['kind']=='potion']
    if kind=='hand':
        pick=[u['reveal_action']for u in unseen if order(u)[0]<=1]
    if kind=='rank':
        pick=[i for i in q['ranked'] if [i]not in offer['words']and q['actions'][i]['kind']in ('card','potion')
              and not q['actions'][i]['action'].startswith('DiscardPotion')][:len(pick)]
    for i in list(dict.fromkeys(pick))[:3]:
        if len(offer['words'])==16:break
        act=q['actions'][i]
        if act['action'].startswith('DiscardPotion')or [i]in offer['words']:continue
        offer['words'].append([i]);offer['kinds'].append('expose');offer['witness'].append(act)
    return offer
class Access(Wave):
    def candidates(self):
        return extend(self.q,super().candidates(),self.cfg['extra'])
