"""Online binding of the public opening to the S8 transition system."""
from env11 import *
import types
api=inputs()
oldmath=api.math8
m,rules=oldmath.m,oldmath.rules
s5,layers=oldmath.fixed_s5,oldmath.layers8
import hardships,hardrun
def game(f):
    foe=rules.math5.FOES[rules.math5.ids(f['board'])]
    if foe in (120,121,122,123,127,128) or foe in hardships.BOSSES.values():
        g=hardships.begin(f)
        if foe==122:
            enemy,=f['board']['enemies']
            start=enemy['max_hp']-enemy['hp']
            assert enemy['max_hp']==80 and 0<=start<=20
            assert not start or set(g.rel)&{'FestivePopper','MercuryHourglass'}
            g.x[64]=21-start
            g.init=(*g.init[:3],*g.x)
        return g
    return m.Game8(f)
def signature(exc):
    fr=traceback.extract_tb(exc.__traceback__)[-1]
    return f'{Path(fr.filename).stem}.{fr.lineno}.{type(exc).__name__}'
class Static:
    # S5's legacy worker is incompatible with S8 states. Its only dynamic probe
    # is deferred to admit8, on the final Game8 with the full state width.
    def __init__(self,u):self.ir=u.ir
    def call(self,g,name,s):
        assert name=='testforce' and s==g.init
        return ['1']
def blocks(f,u):
    before=rules.check.project,rules.check.menu
    try:
        rules.check.project=rules.wire6.OLD_PROJECT
        rules.check.menu=rules.wire6.OLD_MENU
        return set(s5.fixed(f,Static(u))[0]['blocks'])
    finally:
        rules.check.project,rules.check.menu=before
def layer_extra(f,u,base):
    b=f['board']
    def strip(cards):return list(map(layers.base_card,cards))
    if strip(f['deck'])==f['deck']:return []
    view=dict(f,deck=strip(f['deck']),board=dict(b,hand=strip(b['hand']),
                bag=[[layers.base_card(c),n]for c,n in b['bag']]))
    return sorted((blocks(view,u)&layers.RISK)-base)
def admit(frame,u,f):
    b=f['board']
    ids=rules.math5.ids(b)
    foe=rules.math5.FOES.get(ids)
    if foe is None:return ['roster'],None
    rel=set(dict(b['relics']))
    pots=b['potions']
    cards={c['kind'] for c in f['deck']}
    if api.pv.h.blocked(dict(cards=cards,pots=pots)):return ['incompatible-interaction'],None
    if len(pots)>2:return ['belt.size'],None
    slots=b['potion_slots']
    if len(slots)!=len(pots) or len(set(slots))!=len(slots) or any(i<0 for i in slots):return ['belt.invalid'],None
    if not (0<b['hp']<=b['max_hp']<=120 and b['turn']==1 and not b['stars']
      and not any(b[k]for k in ('top','bottom','play','discard','exhaust')) and 5<=len(b['hand'])<=8
      and ((b['phase']=='PlayerPlayPhase' and not b['choice']) or
           ('GamblingChip'in rel and b['phase']=='PlayerTurnStart' and b['choice']))):return ['opening'],None
    if len(f['deck'])>22 or len(b['enemies'])>4:return ['size'],None
    if any(c['cost_modifiers'] or c['replay'] or c['level']>1 for c in f['deck']):return ['printing'],None
    if set(pots)&{'PowerPotion','AttackPotion'} or 'InfernalBlade' in cards:return ['pool'],None
    public=rules.sha(rules.raw(f))
    meta=dict(pots=pots,extra=cards,rels=rel,foe=foe,public=public,rank='live',entry='',donor='')
    rawblocks=blocks(f,u)
    if foe in hardships.BOSSES.values():
        # compare5:198 only decodes ordinary intents. bosswatch checks the actual
        # intent/power vector including starting armor and split HP instead.
        rawblocks.discard('projection.198')
        if foe==204:rawblocks.discard('projection.140')
        if foe==201 and 0<b['enemies'][0]['hp']<=b['enemies'][0]['max_hp']==262:
            rawblocks.discard('enemy.hp-at-start')
        if 'PhotonCut'in cards:return ['boss.lanes'],None
        if foe==203 and 'CentennialPuzzle'in rel:return ['beckon.early_draw'],None
    base=dict(seven=sorted(rawblocks),key=rules.key(meta),public=public)
    extra=layer_extra(f,u,rawblocks)
    # Bind the sealed interaction checks to this display only. open_live has already
    # rebuilt the counters and verified any revival ledger from this observation.
    def memory():
        return None,{'live':dict(history=frame['history'],pet=frame['pet'])}
    layer={'live':dict(key=base['key'],public=public,extra=extra)}
    ctx=dict(vars(rules),sources=memory,restored=lambda _,x:x,layer_risks=lambda:layer,Game8=game)
    ctx['gate_public']=types.FunctionType(rules.gate_public.__code__,ctx)
    check=types.FunctionType(rules.admit8.__code__,ctx)
    risks=oldmath.admission8.additional(f)
    if risks:return risks,None
    bars,g=check(meta,f,base,u)
    if bars:return bars,None
    assert g.enemy==foe
    if foe==201 and g.count[49]:
        if (any(c[3] and c[0] not in (0,2,12,13,19,24,26,29,39,43,50,56,137) for c in g.data)
          or cards&{'FeelNoPainCard','DarkEmbraceCard'} or rel&{'JossPaper','CharonsAshes','BurningSticks'}):
            return ['ringing.veto'],None
    if g.gen or g.pp:return ['pool'],None
    oldmath.wire8.compare8(g,g.init,u,f)
    return [],g
def opening(frame,u):
    try:
        f=m.open_live(lambda **_: [dict(frame)],{})
        return admit(frame,u,f)
    except rules.wide1.EXCEPTIONS as ex:
        return ['bind.'+signature(ex)],None
def tags(frame,g):
    b=frame['board'];rel=set(dict(b['relics']))
    pots=b['potions'];cards={c['kind'] for c in frame['deck']}
    additions=rel&(rules.NEED|{'LizardTail','VexingPuzzlebox','GamblingChip'})
    additions|=set(pots)&(rules.HEALTH|{'DistilledChaos'})
    additions|=cards&{'Feed','StampedeCard','HellraiserCard','Havoc','Cascade','NotYet','ExpectAFight'}
    if b['potion_slots']!=list(range(len(pots))):additions.add('slots')
    if any(layers.base_card(c)!=c for c in frame['deck']):additions.add('layers')
    if g and g.x[121]:additions.add('finite')
    return sorted(additions)
def scan(n,label):
    group=api.cohort('dev',192)
    result=[]
    from tree11 import Tree
    with closing(Tree()) as lab:
        for cell,rows in group.items():
            count=Counter();marks=Counter()
            for j,pair in enumerate(rows[:n]):
                if j%50==0:guard()
                req,_=oldmath.sample('dev',*pair)
                frame,=lab.p(**req,init=True,history=True)
                bars,g=opening(frame,lab.u)
                b=frame['board']
                foe=rules.math5.ids(b)
                flags=tags(frame,g)
                result.append([cell,j,foe,bars,flags])
                count.update([bars[0] if bars else 'ok'])
                if not bars:marks.update(flags)
            info(cell,len(rows[:n]),count.most_common(8),marks)
    info('scan',save('dev/'+label+'.gz',orjson.dumps(result)))
if __name__=='__main__':scan(int(sys.argv[1]),sys.argv[2])
