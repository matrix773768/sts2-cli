"""A non-interactive public first draw. No physical engine, owner or world as input."""
import numpy as np, orjson, itertools, math, functools
from collections import Counter
from hashlib import sha256
ZONES=('hand','top','bottom','bag','discard','exhaust','play')
# All effects with a pre-play generator, forced play, external counter,
# pre-draw choice or damaging cascade are outside this draw law.
PASSIVE=set("""Strength Dexterity Weak Stampede Surrounded Thorns Plating MindRot Frail Disintegration
Vulnerable DemonForm FreeAttack Pyre SelfFormingClay Ringing EnergyNextTurn Regen Clarity Cruelty
DrawCardsNextTurn FeelNoPain Automation Ritual Rupture Vicious Panache RetainHand Unmovable Sloth
Vigor Barricade BlockNextTurn LightningRod Buffer FreePower Fasten NoDraw Intangible Artifact
DoubleDamage IntangiblePlayer DoubleTap FlexStrength""".split())
SPECIAL_RELIC=set("""Pocketwatch Pendulum PollinousCore MercuryHourglass PaelsTears SneckoEye FakeSneckoEye
OrangeDough DivineRight PhylacteryUnbound MiniRegent BigHat DivineDestiny ToastyMittens
RingOfTheDrake""".split())
SPECIAL_CARD=set("""Bolas ThrummingHatchet Bounce KinglyPunch KinglyKick Bombardment
Stardust""".split())
def canon(b):
    # Only the public projection, with unknown middle represented as a sorted multiset.
    return dict(b,bag=sorted(b['bag'],key=lambda r:orjson.dumps(r,option=orjson.OPT_SORT_KEYS)))
def key(b):
    return sha256(orjson.dumps(canon(b),option=orjson.OPT_SORT_KEYS)).hexdigest()
def flatten(b):
    cards=[];zones=[]
    for i,z in enumerate(ZONES):
        zone=[]
        for item in b[z]:
            c,n=item if z=='bag' else (item,1)
            assert n>=1
            for _ in range(n):
                zone.append(len(cards));cards.append(c)
        zones.append(zone)
    return cards,zones
def law(b,cards,zones):
    """Either the entire support or a single disabled branch. At most one partial random pile."""
    p=dict(b['powers']);r=dict(b['relics'])
    def reject(x):return x,[],[],0
    if b['terminal'] or b['phase']!='PlayerTurnStart':return reject('not_C')
    if b['choice'] is not None:return reject('choice')
    if b['round']<=1 or b['turn']<=1:return reject('initial')
    if not any(0<e['hp']<1000000 for e in b['enemies']):return reject('no_target')
    if len(p)!=len(b['powers']):return reject('stack')
    unsafe=sorted(set(p)-PASSIVE)
    if unsafe:return reject('power/'+unsafe[0])
    bad=sorted(SPECIAL_RELIC.intersection(r))
    if bad:return reject('relic/'+bad[0])
    for c in cards:
        if c['kind'] in SPECIAL_CARD:return reject('card/'+c['kind'])
        if 'Slither' in str(c['enchantments']):return reject('slither')
    hand,top,bottom,bag,dis,exhaust,play=zones
    if play or len(hand)>10:return reject('pending')
    if len(bottom)>1:return reject('multiple_bottom')
    count=5+int('Clarity' in p)+p.get('DrawCardsNextTurn',0)-p.get('MindRot',0)
    count+=int('PaelsBlood' in r)+2*int('Fiddle' in r)
    # Natural opening draw bypasses the card-effect NoDraw flag.
    need=min(max(0,count),10-len(hand))
    fixed=list(hand)
    for segment,fresh in [(top,False),(bag,True),(bottom,False),(dis,True)]:
        if need<=0:break
        if fresh and len(segment)>need:
            return 'ok',fixed,segment,need
        fixed.extend(segment[:need])
        need-=min(need,len(segment))
    return 'ok',fixed,[],0
def arrival(c,powers):
    # hooks::modify_card_cost Free{Attack,Power} applies on entry to Hand.
    # The local modifiers and C card stay untouched. All branches of this
    # instance have the same public conditional value, including in M.
    if c['base_cost']>=0 and c['cost']>0 and powers.get('Free'+c['card_type'],0)>0:
        return dict(c,cost=0)
    return c
def single(b):
    c,z=flatten(canon(b));a=law(b,c,z)
    return c,z,a
def enumerate_law(desc):
    status,f,p,k=desc
    assert status=='ok'
    return [(tuple(f)+part,1/math.comb(len(p),k))for part in itertools.combinations(p,k)]
def deal(fixed,pop,count,take,rng,k=16,random_keys=None):
    """0 is the padding entity. All other positions are one-based physical instances.
    Random permutation via i.i.d. continuous ranks. Draw tensor has no sample id feature.
    """
    assert k in (1,4,16)
    n=len(fixed);ans=np.broadcast_to(fixed[:,None,:],(n,k,10)).copy()
    if not n or not take.max():return ans
    width=int(count.max())
    a=rng.random((n,k,width)) if random_keys is None else random_keys
    a=np.where(np.arange(width)[None,None,:]<count[:,None,None],a,2.)
    # Unique draws, including physically distinct copies of the same card.
    m=int(take.max())
    order=a.argsort(axis=-1)[:,:,:m]
    choices=np.take_along_axis(pop[:,None,:width],order,axis=-1)
    # Pack random instances from the right. Fixed cards remain on the left.
    ans[:,:,-m:]=np.where((np.arange(m)<take[:,None,None])[:,:,::-1],choices[:,:,::-1],ans[:,:,-m:])
    return ans
def banks(f,p,n,t,keys,domain,k):
    # Same public state in independent batches gets the same prefix. No identity or private RNG.
    width=max(1,int(n.max()))
    u=np.empty((len(f),k,width))
    for j,h in enumerate(keys):
        if not t[j]:u[j]=0;continue
        seed=int.from_bytes(sha256((str(domain)+'/'+h).encode()).digest()[:16],'little')
        u[j,:,:n[j]]=np.random.default_rng(seed).random((k,n[j]))
        u[j,:,n[j]:]=0
    return deal(f,p,n,t,None,k,u)
