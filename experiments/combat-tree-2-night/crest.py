"""An observed Headbutt prefix before a uniform status insertion."""
from hammer import *
def engine(files,local):
    a=files['aqua.rs']
    files['aqua.rs']=patch(a,'            assert_eq!(s.x[TOP],0);','''            if s.x[TOP]!=0{
                let k=1+s.x[TAIL..TAIL+4].iter().filter(|&&v|v!=0).count();
                assert!(k<=4);s.x[INSERT]=k as u8;
            }''')+'\n'+local('crest')
    k='pub(crate) fn plain_branches(g: &Game, m: Move, physical_slots: bool) -> (u64, Mass) {'
    files['dealing.rs']=patch(files['dealing.rs'],k,k+'''
    if g.enemy==SOUL && m.state.x[INSERT]!=0{return insert_then_deal(g,m,physical_slots)}''')
def shore(f):
    from hardships import begin
    w=projectors();b=f['board']
    names=[c['kind']for c in f['deck']]
    if w.math5.ids(b)==('SoulFysh',)and 'Headbutt'in names:
        assert names.count('Headbutt')==1 and not set(names)&{'HellraiserCard','AggressionCard','OneTwoPunchCard','JugglingCard','Havoc','Cascade','DarkEmbraceCard'}
        assert not set(dict(b['relics']))&{'Abacus','Sundial','RingingTriangle'}
        assert not set(b['potions'])&set(ITEMS+('Duplicator','LiquidMemories'))
        g=begin(f,extra_power=False,known_prefix=True)
        assert g.enemy==203 and g.count[19]==1
        return g
    if 'InfernalBlade'in names and 'Unmovable'in names:
        assert names.count('InfernalBlade')==1 and not set(names)&set(w.wire7.family[:-1])
        assert w.math5.ids(b) in [('BygoneEffigy',),('KinFollower','KinFollower','KinPriest')]
        family=w.wire7.family
        try:
            w.wire7.family=family[:-1]
            g=begin(f)
        finally:w.wire7.family=family
        assert not(g.pp or g.razor or g.variants or g.marks or g.sale) and g.gen
        assert 0<g.count[128]==1 and not g.x[155]
        g.x[155]=1
        g.code=[g.enemy,len(g.data),g.strikes,*sum((list(w.wire7.canon(v))for v in g.data),[])]
        g.init=(*g.init[:3],*g.x)
        return g
    if 'BlessingOfTheForge'in b['potions'] and any(c['enchantments'] for c in f['deck']):
        assert b['potions']==['BlessingOfTheForge']
        assert all(not c['enchantments'] or (c['kind']=='DefendIronclad'and c['enchantments']==[['Nimble',2]])for c in f['deck'])
        def bind(f):
            g=w.Game8(dict(f,board=dict(b,potions=['SkillPotion'])))
            assert not(g.gen or g.pp or g.razor or g.variants or g.marks or g.sale or g.touch)
            for j,v in enumerate(g.data[:]):
                if v[1]or v[0]in (3,66):continue
                card=w.printed8()['DefendIronclad'if v[0]==35 else g.names[j]]
                if v[0]==35:card=dict(card,enchantments=[['Nimble',2]])
                up=w.math5.val(card)
                assert up[:2]==(v[0],1)
                if up in g.data:i=g.data.index(up)
                else:
                    i=len(g.data);assert i<16
                    g.data.append(up);g.tags.append(up[:2]);g.names.append(g.names[j]+'+')
                if int(card['tags'][9:-1])&1:g.x[42+i//8]|=1<<(i%8)
            g.original_pots=tuple(b['potions'])
            g.code=[g.enemy,len(g.data),g.strikes,*sum((list(w.wire7.canon(v))for v in g.data),[])]
            g.x[26]=42
            return g
        return begin(f,bind)
    return gate2(f)
def test(tag='v22',dst='crest'):
    suite({'D':land(3,26000)},tag,dst,['4_10','25_5','25_6','5_8'],entry=shore)
def sandy(tag='v22',dst='sandy'):
    suite({'D':land(3,26000)},tag,dst,['24_1'],entry=shore)
def round2(tag='v22',dst='beach'):
    suite({'D':land(3,26000)},tag,dst,['24_1','25_5','25_6'],entry=shore)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
