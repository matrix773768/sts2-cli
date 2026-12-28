"""Wide but non-generating Soul Fysh. Reserve all priced attacks below slot 16."""
from outpost import *
import widegate
def clock(probe,request):
    import memory8
    f,=probe(**request,history=True);h=f.pop('history');revs=f.pop('revivals')
    b=f['board'];rel=set(dict(b['relics']))
    assert rel=={'BurningBlood','NewLeaf','Pendulum','Gorget','PotionBelt'}
    facts,err=memory8.derive(rel,h,f['pet'])
    assert not err or err==['pendulum.final-end']
    assert len(b['hand'])==6 and b['turn']==1 and facts['prior_turns']%3==2
    assert len(f['deck'])>=11 and not b['choice'] and not b['discard']and not b['exhaust']
    return dict(f,**facts)
def gate(f):
    w=initjade();b=f['board']
    assert len(b['hand'])==6 and f['prior_turns']%3==2
    assert set(dict(b['relics']))=={'BurningBlood','NewLeaf','Pendulum','Gorget','PotionBelt'}
    assert b['potions']==['VulnerablePotion']
    high={'Inflame','AscendersBane'}
    extra=[(c['kind'],w.math5.val(c))for c in f['deck']if c['kind']in high]
    assert extra==[('AscendersBane',(3,0,0,0,0,0)),('Inflame',(8,0,1,0,0,0))]
    t=dict(f,deck=[c for c in f['deck']if c['kind']not in high],board=dict(b,
        bag=[[c,n]for c,n in b['bag']if c['kind']not in high],hand=[c for c in b['hand']if c['kind']not in high]))
    g=begin(t)
    assert g.enemy==203 and g.x[74]==1 and not (g.touch or g.variants or g.razor or g.pp or g.gen or g.tangled or g.sale or g.marks)
    assert not any(c['cost_modifiers']or c['enchantments']for c in f['deck'])
    g=widegate.add_types(g,f,extra)
    assert [t[0]for t in g.data]==[0,1,2,6,12,13,23,26,42,47,51,56,73,86,52,213,3,8]
    g.n=len(f['deck'])
    assert g.count==Counter(w.math5.tag(c)[0]for c in f['deck'])
    assert g.strikes==sum(int(c['tags'][9:-1])&1 for c in f['deck'])
    assert all(not (g.x[42+j//8]>>(j%8)&1) or g.data[j][3]for j in range(16))
    return g
@lru_cache(1)
def initjade():
    w=setup_late()
    old=widegate.menu
    def menu(g,f):
        if not g.count[51]:return old(g,f)
        v={};b=f['board'];assert not b['choice']
        for i,q in enumerate(f['detail']):
            if q=='EndTurn':a=0
            elif q.startswith('DrinkPotion'):
                assert b['potions']==['VulnerablePotion']and 'target: Some(0)'in q
                a=84
            elif q.startswith('DiscardPotion'):a=83
            else:
                assert q.startswith('PlayCard')
                j,*rest=map(int,re.findall(r'\d+',q))
                c=b['hand'][j];slot=g.slot(c)
                assert all(t==8 and n<0 for n,t in c['cost_modifiers'])
                assert rest==([0]if c['target']=='Enemy'else[])
                a=(1 if slot<16 else 65)+slot*4
            v.setdefault(a,i)
        return v
    widegate.menu=menu
    return w
def run(tag='w5',dst='jade',arms='Leaf,Rotate,Tree,Press'):
    initjade()
    old=match8.open_live
    try:
        match8.open_live=clock
        play(tag,dst,'51_7',gate,arms,script='jade')
    finally:match8.open_live=old
def proof(dst='jade',label='JADE'):prove(initjade(),dst,label,gate)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
