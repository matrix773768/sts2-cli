"""Canonical public contracts. No observation after this board enters generation."""
from typing import NamedTuple
class Q(NamedTuple):
    family:int
    op:str
    target:int=0
    damage:int=0
    block:int=0
    reserve:int=0
    subject:str=''
    forbid:int=0
    horizon:int=1
    unit:str='block'
    depth:int=3
    origin:str='current'
    stop:str='pre-reveal live prefix'
    policy:str='existential no potion'
def cards(b):
    return [c for k in ('top','hand','bottom','discard') for c in b[k]]+[c for c,n in b['bag']]
def alive(e):return 0<e['hp']<1000000
def queries(b,transfer=False):
    es=b['enemies']
    target=next((i for i,e in enumerate(es) if alive(e)),0)
    other=next((i for i,e in enumerate(es) if i!=target and alive(e)),target)
    # Binding chooses an equivalence class, not an unobserved draw or card UID.
    stock=cards(b)
    name=next((x['kind']for x in b['top']),None) or next((x['kind'] for x in stock if x['kind'] in
        ('Headbutt','Inflame','PommelStrike','ShrugItOff','DemonFormCard','BattleTrance')),None) or 'StrikeIronclad'
    if transfer:return [Q(1,'joint',target,13,5),Q(1,'joint',target,8,4,1)]
    return [
        Q(1,'joint',target,6,5),Q(1,'joint',target,6,5,1),Q(1,'joint',target,12,5),
        Q(2,'maxBlock',target,6),Q(2,'maxDamage',target,block=5,unit='damage'),Q(2,'minPaid',target,6,5,unit='paid'),
        *[Q(3,k,target,block=5 if k=='payBoth' else 0,subject=name,unit='indicator')for k in ('access','pay','payBoth','use','toTop')],
        *[Q(4,'substitute',target,6,5,0,forbid=i) for i in range(4)],Q(4,'substitute',target,6,5,1),
        Q(5,'kill',target,unit='indicator',stop='kill or terminal'),
        Q(5,'pressure',other,unit='incoming',stop='kill or terminal'),
        Q(6,'grow',target,subject='Strength',unit='power'),
        Q(6,'grow',target,block=5,subject='Strength',unit='power'),
        Q(6,'active',target,subject='Vigor',unit='power'),
        Q(6,'active',target,subject='DemonForm',unit='power'),
        Q(6,'active',target,subject='Strength',unit='power')]
def paired_question(side):
    return Q(2,'maxBlock',0,6,depth=2,origin='beforeEnd' if side else 'current',
             policy='end then first D only' if side else 'existential no potion')
def scale(q):
    return dict(indicator=1,damage=30,paid=10,block=20,power=5,incoming=30)[q.unit]
