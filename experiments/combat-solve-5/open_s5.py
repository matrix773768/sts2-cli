"""B0. Import facts, not the old profile verdict. No substitutions for math or native."""
from ctx_s5 import *
from extend_ss import classify
from survey_ss import allow
from collections import Counter
from functools import partial
import traceback
# Code-supported direct payments, post-play, state powers, exhaust/choice, and draw forks.
# The recipe register is checked independently by combo() and Game.check_table.
DIRECT=set(range(21))|set(range(23,40))|set(range(41,60))|{64,65,67,68,70,71,72,73,74,77,78,79,80,81,82,83,84,85,86,87,88,89,90,91,92,93,94,95,96,97}|set(range(103,118))
# No combat effect until a separate producer has been implemented, or the fallback
# attacks cannot be represented. Keep unsupported bits out even in denied rows.
DIRECT-={34,45}
REPEAT={0,1,2,4,5,12,13,16,24,42,55,56,39,47,96,23}
FORCE={0,2,4,5,6,11,12,13,14,17,23,24,26,29,30,38,39,42,47,48,50,52,56,58,115,43,121}
STR_INTENT={107,101,4,7,100,0,105,106,111,114,124,117,129}
MISS={'joint.effects','joint.roster-effects','joint.listeners','joint.summon-or-control','joint.consumable','joint.area','joint.passive','joint.modifier','joint.chain-scale','joint.weak','joint.reflect','joint.sown-chain','joint.energy','watch','auto','auto-play','auto-end','auto-listen','roll','return-hit','foe-strength','discount','joint.roster','target-debuff','mixed-potions','red-roster','joint-potions','joint.instance','growth-slot','joint.finite','generate.attack-timing'}
def inspect(f,u,version='b0',game=Extended):
    b=f['board'];deck=f['deck'];counts=Counter(c['kind']for c in deck);cards=set(counts)
    rel=set(dict(b['relics']));pots=set(b['potions']);powers=dict(b['powers'])
    e=math5.FOES.get(math5.ids(b))
    gaps,bind,used=combo(f,u.ir)
    z={v for v in gaps if v not in MISS and not v.startswith(('joint.card.','binding.','projection.','mapping.','card.','roster.'))}
    def block(when,reason):
        if when:z.add(reason)
    if e==113 and b['gold']>255:z.add('wallet.byte')
    g=None;fault=[];ids=set();atk=set();strike=set();auto=set();tags=[]
    for c in deck:
        name=c['kind']
        try:
            base=wide1.base(c);v=math5.val(base);i=v[0];tags.append(v)
        except wide1.EXCEPTIONS:
            if name not in math5.KINDS:z.add('card.'+name)
            elif not c['enchantments']:z.add('bind.card.'+name)
            continue
        ids.add(i)
        if c['card_type']=='Attack':
            atk.add(i)
            if not v[3] or v[5]not in (1,2,3)or i not in FORCE:auto.add(name)
            if int(c['tags'][9:-1])&1:strike.add(i)
        if i==76:z.add('generation.attack')
        elif i not in DIRECT and name not in u.ir:
            z.add('pending.'+name if i in (40,60,69,75,98,99,100,101,102) else 'card.'+name)
    if e is None:z.add('roster.'+'+'.join(math5.ids(b)))
    if len(b['potions'])>1 and tuple(b['potions']) not in wide1.old.PAIRS:z.add('pair.codec')
    if 'joint.finite'in gaps:z.add('life.binding')
    if 'RedMask'in rel and 'red-roster'in gaps:z.add('red.binding')
    block(counts['Rampage']>1 or {'Rampage','Claw'}<=cards,'growth.slot')
    if 56 in ids:block(e not in STR_INTENT,'strength.intent')
    if 49 in ids:
        block(counts['StampedeCard']>1,'auto.multiple')
        block(auto,'auto.resume')
        block('LiquidMemories'in pots,'auto.free-slot')
        block(bool({55,94}&ids or 'Duplicator'in pots),'auto.repeat')
    if 51 in ids:
        block(14 in ids,'discount.copies')
        block(bool({27,47,49}&ids or 'LiquidMemories'in pots),'pending.discount-price')
        block('StrikeDummy'in rel or 'SoldiersStew'in pots,'discount.strike-mask')
    if 55 in ids or 94 in ids or 'Duplicator'in pots:
        repeat=ids-{3,33,36,53}if 'Duplicator'in pots else atk if 94 in ids else {55}
        block(repeat-REPEAT or e==105 or bool(rel&{'GremlinHorn','OrnamentalFan','LetterOpener','JossPaper'}) or ids&{48,72},'repeat.resume')
        block('LiquidMemories'in pots or 'RazorTooth'in rel,'repeat.alias')
    if 'SoldiersStew'in pots:block(strike-{0,12,13},'stew.strike')
    block(42 in ids and bool( (ids&{78,97}) or 'LiquidMemories'in pots or 'JossPaper'in rel),'cinder.exhaust')
    block(73 in ids and ids&{14,10,20},'pending.draw-scale')
    block(bool(ids&{71,74})and (e in (105,107,113) or ids&{10,31,79,30,82}),'pending.injury-drain')
    block(65 in ids and (ids&{23,29,41,83,113}or 'VulnerablePotion'in pots),'vicious.hook')
    if 'GremlinHorn'in rel and (len(b['enemies'])>1 or e in (111,113,118)):
        block(atk-{0,2,5,12,13,14,42,48}or 18 in ids or e in (111,113,118)or pots&{'FirePotion','ExplosiveAmpoule'},'horn.continuation')
    if 'RazorTooth'in rel:
        block(bool({43,121,51,49}&ids),'raise.fork')
    if 'Permafrost'in rel:
        block(any(c['card_type']=='Power' and c['kind']not in ('Inflame','InfernoCard','StampedeCard','CrimsonMantle')for c in deck),'frost.power')
    block('MiniatureCannon'in rel and any(c['kind']in ('RipAndTear','SwordBoomerang')and c['level'] for c in deck),'volley.cannon')
    block('TuningFork'in rel and e!=114,'fork.counter')
    for t in rel&{'ArtOfWar','Candelabra'}:z.add('listener.'+t)
    block('CentennialPuzzle'in rel and (e==105 or ids&{10,82,37,54}),'puzzle.trigger')
    reflect=bool('Thorns'in powers or 'Caltrops'in cards or 86 in ids or 'LiquidBronze'in pots)
    direct=bool(pots&{'FirePotion','ExplosiveAmpoule'}or 'LetterOpener'in rel or 37 in ids)
    block(reflect and e in (107,111,113,115,116,118),'death.reflect')
    block(direct and e in (107,113,111),'death.secondary')
    block(e==113 and (ids&{43,121,42,73,23}or 49 in ids),'surprise.fork')
    block(49 in ids and bool({19,20,44}&atk),'auto.resume')
    block(55 in ids and 51 in ids,'discount.spiral')
    block(e in (111,118) and pots&{'FirePotion','VulnerablePotion','WeakPotion'},'summon.potion-index')
    block(e==105 and bool(ids&{43,121})and 49 in ids,'reflected.auto')
    block(e==105 and 74 in ids and bool(ids&{43,121}),'reflected.injury')
    block(e in (106,108,117,118,129)and 97 in ids and 'JossPaper'in rel,'pending.exhaust-draw')
    # Price reads the per-card discount before Tangled. No shared lane.
    block(14 in ids and 10 in ids,'pending.copy-scale')
    block('LiquidMemories'in pots and bool(ids&{44,65,73,84}),'pending.free-discard')
    if any(map(wide1.sown,deck)):
        block(counts['Bash']!=1 or bool(cards&{'Havoc','StampedeCard','OneTwoPunchCard','Armaments','Cascade'}) or 'RazorTooth'in rel or 'Duplicator'in pots,'sown.binding')
    try:
        g=game(f)
        check.project(g,g.init,b);check.menu(g,f)
    except wide1.EXCEPTIONS as exc:
        frame=traceback.extract_tb(exc.__traceback__)[-1]
        fault=[Path(frame.filename).name,frame.name,frame.lineno,type(exc).__name__]
        why=frame.line or ''
        if 'len(self.data)'in why:z.add('type-cap')
        elif 'len(set(self.tags))'in why:z.add('bind.tags')
        elif 'n==1 or v[3]'in why:z.add('discount.copies')
        elif 'self.enemy in EASY'in why:z.add('red.binding')
        elif frame.name in ('project','menu'):z.add('projection.'+str(frame.lineno))
        elif not z:z.add('unresolved.'+frame.name+'.'+str(frame.lineno))
        g=None
    if g is not None and 49 in ids and not z:
        block(u.call(g,'testforce',g.init)!=['1'],'auto.resume')
    return dict(gaps=gaps,bind=bind,used=used,blocks=sorted(z),error=fault,static=not z,classes=len(g.data)if g else None),g
def verify_menu(f,g,u,a):
    try:
        assert g and u.call(g,'identity',g.init)==['combat-math/1/v0.113.0']
        menu=check.compare(g,g.init,u,f)
        a['menu']=sha(raw(sorted(menu.items())))
        a['legal']=len(menu)
    except wide1.EXCEPTIONS as exc:
        a['blocks'].append('menu.'+traceback.extract_tb(exc.__traceback__)[-1].name)
        a['failure']=str(exc)[:240]
def audit():
    tally=Counter();data=[];u=Engine('candidate')
    t=time.perf_counter();start=time.process_time()
    try:
        for r,f in stream():
            a,g=inspect(f,u)
            assert a['gaps']==r['gaps']and a['used']==r['unlock']
            stage,why=assess(u,r,f)
            assert (stage,why)==(r['stage'],r['why'])
            if a['static']:verify_menu(f,g,u,a)
            key=(r['room'],stage!='deny',not a['blocks']);tally[key]+=1
            data.append(dict(rank=r['rank'],key=sha(raw([r['entry'],r['donor']])),**a))
            if len(data)%2048==0:print(len(data),round(time.perf_counter()-t,2),tally)
    finally:u.close()
    assert sum(v for k,v in tally.items()if k[1])==2039
    print('single',Counter(d['blocks'][0]for d in data if len(d['blocks'])==1).most_common(34))
    print('lost',Counter(k for r,d in zip(parent(),data)if r['stage']!='deny'for k in d['blocks']))
    save(sys.argv[1]+'.gz',data)
    save(sys.argv[1]+'.json',dict(at=now(),binary=BINARY,code=hashfile(Path(__file__)),data=hashfile(Z/(sys.argv[1]+'.gz')),wall=time.perf_counter()-t,cpu=time.process_time()-start))
if __name__=='__main__':audit()
