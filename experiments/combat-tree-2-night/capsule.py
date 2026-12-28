"""An opt-in answer policy for doors causing unsupported automatic play.
The initializer binds actual potions and never admits other grant channels.
"""
from lastgate import *
import extend
from build1 import replace as patch
ITEMS=('AttackPotion','PowerPotion')
def engine(files):
    s=files['generation.rs']
    k='fn grade(g:&Game,s:&State,id:u8,threat:i32)->i32{'
    s=patch(s,k,'''pub fn restricted(s:&State)->bool{
    s.x[ROOM]!=206 && s.x[LENGTH]==245
}
'''+k+'''
    if id<96{
        if !restricted(s) || s.x[CHEAP]!=0 || size(s.h)>=10{return 0}
        let Ok(c)=result_at(id) else{return 0};
        let Ok(j)=slot(g,c) else{return 0};
        if j<g.n && s.x[GLYPH+j]!=0{return 0}
        let value=match id{
            3=>68,4=>6+armor(&s.x).min(50) as i32,6=>18,9=>28,
            15=>21+threat.clamp(0,5)*6,16=>32,17=>26,23=>24,29=>30,
            30=>22,32=>48,
            66=>20,67=>32,68=>26,70=>67,71=>15,73=>18,74=>47,77=>54,
            78=>12,80=>31,
            _=>return 0,
        };
        return value*256+(255-id)as i32
    }''')
    s=patch(s,'|| s.x[LIVE]<96{return None}','|| (s.x[LIVE]<96 && !restricted(&s)){return None}')
    s=patch(s,'let (base,n)=suit(m.state.x[FORK])?;', '''let (base,n)=match m.state.x[FORK]{
        OFFER_FORK if restricted(&m.state)=>(1,33),
        POWER_FORK if restricted(&m.state)=>(65,18),
        fork=>suit(fork)?
    };''')
    s=patch(s,'    post_drink(&mut s);\n    let mut left','    if base>=96{post_drink(&mut s)}\n    let mut left')
    s=patch(s,'    assert_eq!(d,v.iter().map(|x|x.1).sum::<u64>());','    if base==65{for (r,_) in &mut v{prune_history(g,r)}}\n    assert_eq!(d,v.iter().map(|x|x.1).sum::<u64>());')
    s=patch(s,'for fork in [BLUE_FORK,WHITE_FORK]','for fork in [BLUE_FORK,WHITE_FORK,POWER_FORK,OFFER_FORK]')
    k='            let (d,expected)=resolve_market(&g,m).unwrap();'
    s=patch(s,k,'''            let m=if matches!(fork,POWER_FORK|OFFER_FORK){
                assert!(resolve_market(&g,m).is_none());
                s.x[LENGTH]=245;s.x[ROOM]=198;s.x[164]=2;s.x[155]=1;
                Move::new(s)
            }else{m};
'''+k)
    k='assert_eq!(market_rank(d,b.x[LIVE..LIVE+3].try_into().unwrap()),Ok(i));'
    s=patch(s,k,'''let ids=b.x[LIVE..LIVE+3].try_into().unwrap();
                assert_eq!(match fork{OFFER_FORK=>offer_rank(ids),POWER_FORK=>power_rank(ids),
                    _=>market_rank(d,ids)},Ok(i));''')
    files['generation.rs']=s
def host(s):
    for i in (26,158):
        k=f'matches!(s.x[{i}],51|52)'
        s=patch(s,k,k+f'||(restricted(&s)&&matches!(s.x[{i}],28|29))')
    return patch(s,'||x[383]!=0{','|| (x[383]!=0 && !restricted(s)){')

def restricted(f,extra=False):
    w=install();b=f['board'];p=b['potions'];names={c['kind']for c in f['deck']}
    assert len(p)<=2 and sum(t in ITEMS for t in p)==1,'exactly one catalogue'
    assert not set(p)&set(market.MARKET+['LiquidMemories','TouchOfInsanity','BlessingOfTheForge','DistilledChaos','Duplicator','BottledPotential','DropletOfPrecognition']),'other suspend'
    assert not names&{'DualWield','InfernalBlade','Armaments','ExpectAFight','AggressionCard','Afterlife','MyShinies'},'slot use'
    # Native powers/attack catalogues in older constructors reserve history
    # and upgrade slots for every response. Only allocate what can be reached.
    temp=dict(f,board=dict(b,potions=['SkillPotion' if m in ITEMS else m for m in p]))
    g=w.Game8(temp)
    assert not (g.gen or g.pp or g.razor or g.touch or g.sale or g.tangled),'aliases'
    assert not any(g.count[k]for k in (40,51,94,99,126,135)),'automatic'
    if g.count[125]:
        assert extra and g.enemy==201 and 'AttackPotion'in p and not any(g.count[k] for k in (49,124))
        allow={0,12,13,26,48}
        if extra=='nested':
            assert sum(c['kind']=='PommelStrike'for c in f['deck'])==1 and (6,0) in g.tags
            assert not names-{'PommelStrike','StrikeIronclad','DefendIronclad','Bash','BattleTrance','SetupStrikeCard','AscendersBane','Peck','Taunt','HellraiserCard','TwinStrike','MoltenFist'}
            assert set(g.rel)<={'BurningBlood','Pomander','Vajra','PotionBelt','PaperPhrog'}
            allow.add(6)
        assert {v[0] for i,v in enumerate(g.data) if g.x[42+i//8]&(1<<(i%8))}<=allow
    assert len(g.data)<16 and not g.x[383] and g.enemy!=206,'capacity'
    assert not set(g.rel)&{'BeltBuckle','ReptileTrinket','UnsettlingLamp','VexingPuzzlebox'},'listeners'
    g.gen=ITEMS[0]in p;g.pp=ITEMS[1]in p;g.original_pots=tuple(p)
    g.views={};g.restricted=True
    for i,k in enumerate(p):
        j=(26,158)[i]
        assert g.x[j]==(51 if k in ITEMS else w.math5.POT_CODE[k]),(g.x[j],k)
        g.x[j]=w.math5.POT_CODE[k]
    g.x[383]=245;g.init=(*g.init[:3],*g.x);g.start=(*g.start[:3],*g.x)
    return g
def physical(f):
    w=install();b=f['board']
    assert w.math5.ids(b)!=('BygoneEffigy',) or not any(v['enchantments']and v['card_type']=='Attack'for v in f['deck'])
    from hardships import begin
    return begin(f,restricted)
def ordinary(f):
    g=restricted(f);b=f['board']
    assert 0<b['hp']<=b['max_hp']<=120
    assert not g.variants,'variants'
    if 'RedSkull'in g.rel:g.x[122]=1+int(b['hp']<=b['max_hp']//2)
    g.x[120:122]=[b['hp'],b['max_hp']]
    g.x[377]=198
    g.init=(*g.init[:3],*g.x)
    return g
def attempts():
    for k in ['18_5','11_5','21_7','23_7']:
        v=get('domain/'+k+'-D0.gz')
        try:
            g=physical(fresh()[k]['frame']|v['facts'])
            print(k,g.names,g.x[26],g.x[158])
        except Exception:print(k,traceback.format_exc()[-230:])
def permitted():
    for r in extend.manifest():
        p=r['frame']['board']['potions']
        if not set(p)&set(ITEMS):continue
        # Isolate unsupported card adapters, enchantments, counters and
        # unhandled other items. Only test combinations on the new resolver.
        if any(x.startswith(('card.','potion.','relic.','memory.','withdraw','enemy.','glyph.','zone','listener.')) for x in r['issues']):continue
        yield r
def survey():
    ds=Counter()
    for r in permitted():
        try:
            g=ordinary(extend.restore(r))
        except Exception as e:ds[exc(e)]+=1;continue
        ds['PP' if g.pp else 'Attack']+=1
        print(r['rank'],r['room'],r['issues'])
    print(ds)
def test():
    suite({'D':land(3,22000)},'v18','coins',['18_5','11_5','21_7','23_7'],entry=physical)
def batch():
    fam={r['rank']:dict(r,key=r['rank'])for r in permitted()}
    suite({'D':land(3,22000)},'v18','coinsDEV',list(fam),fam=fam,entry=ordinary)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
