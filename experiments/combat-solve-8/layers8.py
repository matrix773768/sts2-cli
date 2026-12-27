"""Retest listener, cost and producer interactions with the base class visible."""
from ctx8 import *
import fixed_s5,open_s5
RISK={'auto.multiple','auto.resume','auto.free-slot','auto.repeat','discount.copies','pending.discount-price','discount.strike-mask',
      'repeat.resume','repeat.alias','stew.strike','cinder.exhaust','pending.draw-scale','pending.injury-drain','vicious.hook',
      'horn.continuation','raise.fork','frost.power','volley.cannon','puzzle.trigger','death.reflect','death.secondary',
      'surprise.fork','discount.spiral','summon.potion-index','reflected.auto','reflected.injury','pending.exhaust-draw',
      'pending.copy-scale','pending.free-discard','timing.pending-rage','growth.slot','pending.Havoc','pending.Thrash',
      'pending.Armaments','pending.Cascade','pending.FiendFire','pending.SculptingStrike'}
def base_card(c):
    return c if (c['kind'],c['enchantments'])in [('DefendIronclad',[['Nimble',2]]),('StrikeIronclad',[['Spiral',1]])] or wide1.sown(c) else dict(c,enchantments=[])
def check_layers():
    preflight();rows=read(Z/'gates.gz')
    check.project=wire6.OLD_PROJECT;check.menu=wire6.OLD_MENU
    math5.POT_CODE.pop(ATT,None);math5.SINGLE.pop(28,None)
    u=fixed_s5.New('b1')
    out={};c=Counter()
    try:
        for (r,f),a in zip(frames(),rows,strict=True):
            if not any(v['enchantments'] and base_card(v)!=v for v in f['deck']):continue
            b=f['board'];assert key(r)==a['key']
            h=dict(f,board=dict(b,hand=list(map(base_card,b['hand'])),bag=[[base_card(v),n]for v,n in b['bag']]),
                   deck=list(map(base_card,f['deck'])))
            obs,_=fixed_s5.fixed(h,u)
            extra=sorted((set(obs['blocks'])&RISK)-set(a['raw']))
            out[r['rank']]=dict(key=key(r),public=a['public'],checked=obs['blocks'],extra=extra)
            c.update(extra)
    finally:u.close()
    print(len(out),c)
    save('layers.gz',out)
if __name__=='__main__':check_layers()
