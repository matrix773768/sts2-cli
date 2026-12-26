"""Bind native observations once. Full extended state, no joint signature exception for M."""
from ctx import *
import support5 as old
import portfolio5 as port
import math5,compare5 as check
from trial import Probe
from panel1 import frames,sample,authorized
import mixqa5
OBTAIN={'NewLeaf','ArcaneScroll','NutritiousOyster','NeowsTalisman'}
PLUS=set('MoltenFist Salvo Equilibrium FeelNoPainCard BloodWall NeowsFury InfernoCard'.split())
EFFECT=set(mixqa5.EFFECTS)|PLUS
EXCEPTIONS=(KeyError,IndexError,TypeError,AssertionError,ValueError,OverflowError,StopIteration)
class Wide(math5.Machine):
    def __init__(self,tag):
        self.d=M/'build'/tag
        self.meta=read(self.d/'meta.json')
        self.width=163;self.legacy=False
        exe=self.d/'math.exe'
        assert hashfile(exe)==self.meta['binary']
        self.p=subprocess.Popen([exe],stdin=-1,stdout=-1,cwd=self.d)
def sown(c):return c['kind']=='Bash'and c['enchantments']==[['Sown',1]]
def base(c):return dict(c,enchantments=[]) if sown(c) else c
def facts(f):
    # The only two temporary adaptations while calling the parent constructor:
    # verify the whole inventory first, restore the energy and the Sown bit immediately.
    b=f['board'];r=dict(b['relics'])
    lantern='Lantern'in r and b['energy']==4 and b['max_energy']==3
    active=any(map(sown,f['deck']))
    if active:
        assert sum(c['kind']=='Bash'for c in f['deck'])==1
        assert sum(map(sown,math5.keys(b)))==1
        assert 'RazorTooth'not in r and 'Duplicator'not in b['potions']
        assert not {'Havoc','StampedeCard','OneTwoPunchCard','Armaments','Cascade'}&{c['kind']for c in f['deck']}
    y=dict(b,hand=list(map(base,b['hand'])),bag=[[base(c),n]for c,n in b['bag']],
           energy=3 if lantern else b['energy'])
    return dict(f,board=y,deck=list(map(base,f['deck']))),active,lantern
class Game(math5.Game):
    def __init__(self,f):
        self.maxhp=f['board']['max_hp']
        view,active,lantern=facts(f)
        super().__init__(view)
        self.x[159]=int(active)
        self.x[18]+=int(lantern)
        self.init=(*self.init[:3],*self.x)
        self.start=(*self.start[:3],*self.x)
    def slot(self,c):return super().slot(base(c))
def components(f):
    b=f['board'];k={c['kind']for c in f['deck']};r=set(dict(b['relics']))
    return sorted(({name for name in k if name not in NAMES2}|r&OBTAIN|
        ({'Sown'}if any(map(sown,f['deck']))else set())|r&{'Lantern'}))
def joint(f,g,finite):
    b=f['board'];k=Counter(c['kind']for c in f['deck']);rels=set(dict(b['relics']))&old.ACTIVE
    # Preserve the old public mechanism gates, never the signature shortcut.
    i=g.enemy;gap=set()
    if i not in [0,4,7,18,19,*range(100,120),124,125,126,129]:gap.add('joint.roster')
    if i==109 and 'TrackerRubyRaider'in math5.ids(b):gap.add('joint.tracker')
    if i in (113,118,111,109)and ('Thunderclap'in k or 'GremlinHorn'in rels):gap.add('joint.area')
    if any(c['enchantments'] and not sown(c)for c in f['deck']):gap.add('joint.modifier')
    if k['Rampage']>1:gap.add('joint.instance')
    if 'Thorns'in dict(b['powers'])and i not in (0,4,7,18,19,100,101,102,103,104):gap.add('joint.reflect')
    if rels&{'OrnamentalFan','LetterOpener'} and i in (105,107,111,113,118):gap.add('joint.passive')
    if b['potions'] and i in (107,111,113,118,119):gap.add('joint.summon-or-control')
    if finite:gap.add('joint.finite')
    if k['Anger']and k['Bloodletting']:gap.add('joint.chain-scale')
    if k['Uppercut']and g.enemy==4 and k['MoltenFist']>1:gap.add('joint.weak')
    if not rels<=set(mixqa5.RELS):gap.add('joint.listeners')
    if not set(b['potions'])<=set(mixqa5.POTION):gap.add('joint.consumable')
    if 'Plating'in dict(b['powers'])and 'Vambrace'in rels:gap.add('joint.guard')
    if 'LiquidBronze'in b['potions']and i not in (0,4,7,18,19,100,101,102,103,104):gap.add('joint.reflect')
    extra=set(k)-old.ORDINARY
    if extra:
        if i not in (0,4,7,18,19,100,101,102,103,104,110,112,124,125,126):gap.add('joint.roster-effects')
        if not extra<=EFFECT:gap.update('joint.card.'+name for name in extra-EFFECT)
        if sum(k[n]for n in extra)>3:gap.add('joint.effects')
        if not set(dict(b['powers']))<={'Strength','Dexterity','Thorns'}:gap.add('joint.passive')
        if len(rels)>2:gap.add('joint.listeners')
    if g.x[159] and ('NeowsFury'in k or 'Anger'in k):gap.add('joint.sown-chain')
    if g.x[159] and k['Bloodletting']:gap.add('joint.energy')
    return gap
def screen(f,new):
    try:
        view=facts(f)[0]if new else f
        e,c,o,finite=old.inventory(view)
        if new:
            o-={'relic.'+r for r in OBTAIN}
            if f['board']['energy']==4:o.discard('relic.Lantern')
        g=None;gap=set()
        if not e|c|o:
            try:
                g=(Game if new else math5.Game)(f)
                check.project(g,g.init,f['board'])
                gap=joint(f,g,finite)if new else old.joint(f,finite)
            except EXCEPTIONS as ex:gap={'binding.'+traceback.extract_tb(ex.__traceback__)[-1].name}
        reason=e|c|o|gap
        route=('finite' if finite else 'fixed') if not reason else 'none'
        if not new and reason:
            try:
                if port.dg.eligible(f):route='defer'
                elif any(c['kind']=='InfernalBlade'for c in f['deck'])and port.bg.legal_scope(f,True):route='blade'
                if route!='none':reason=e=c=o=set()
            except EXCEPTIONS:pass
        return dict(enemy=int(not e),deck=int(not c),other=int(not o),admit=int(not reason),agent=route,missing=sorted(reason))
    except EXCEPTIONS as ex:
        return dict(enemy=None,deck=None,other=None,admit=0,agent='none',missing=['mapping.'+traceback.extract_tb(ex.__traceback__)[-1].name])
def static(part,tag):
    # All legacy calibration entries must be build-authorized before checking frozen eligibility.
    dev,ent,guard=authorized('build')
    for r in panel():
        if read_split[r['world_key']]!='excluded':guard(r)
    table=[];opportunity=Counter();source=Counter()
    for z in frames(part):
        r=z['r'];f=z['f'];old1=screen(f,False);new=screen(f,True)
        table.append(dict(entry=r['entry_key'],world_key=r['world_key'],room=r['room'],enc=r['enc'],rank=r['rank'],part=part,
                     components=components(f),old=old1,new=new))
        if old1['missing']:opportunity[tuple(old1['missing'])]+=1
        source[old1['admit'],new['admit']]+=1
    print(part,len(table),source,opportunity.most_common(12),flush=True)
    put1(f'{tag}/{part}.gz',table)
read_split=read(J/'split.gz')
def send(g,s,m,v,j):
    if len(v)==1:return v[0],[]
    bills=[]
    for t,cap in [(2,120000),(1,300000),(1,1800000)]:
        q=m.solve(g,s,t,mode=3,limit=cap,cap=65000)
        bills.append(dict(t=t,limit=cap,answer=q))
        if 'act'in q:return q['act'],bills
    raise ValueError('incomplete expectation')
def walk(lab,m,inp,policy=send,game=Game,step_hook=None):
    f=check.history(lab(**inp)[0],inp);g=game(f);g.maxhp=f['board']['max_hp'];s=g.init
    hp=f['board']['hp'];log=[];loss=0
    while s is not None:
        acts=check.compare(g,s,m,f)
        if step_hook:step_hook(f,g,s,m,acts)
        assert len(log)<180
        a,pricing=policy(g,s,m,sorted(acts),len(log))
        idx=acts[a];nf,=lab(actions=[idx])
        y,paid,w,d=check.audit_edge(g,s,a,m,hp,nf)
        log.append(dict(state=list(map(str,s)),public=sha(raw(f)),idx=idx,action=a,label=g.label(a),weight=w,
                  den=d,price=paid,paid=nf['paid'],quote=pricing,menu=sorted(acts)))
        loss+=paid;hp=(y[123]if y else nf['settled'])if g.x[121]else hp-paid
        f=nf;s=y
    return dict(states=log,tape=[x['idx']for x in log],loss=loss,dead=int(hp==0),settled=f['settled'],terminal=sha(raw(f)),key=g.code)
if __name__=='__main__':static(*sys.argv[1:])
