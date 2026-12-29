"""Post-lock rule repairs. Retain the first run and its entire build tree."""
from panel12 import *
import compact12 as compact
import live12 as live
import engine12 as e
import join12 as pack
import rebind12 as mapping
import inspect
api=inputs()
TARGET='queue3'
REPAIR=OUT/'repair'
NEW=REPAIR/'build'
def corrected():
    a=e.revised()
    def repl(name,before,after):
        f='engine/'+name+'.rs'
        a[f]=once(a[f],before,after)
    # The source attack has already fired. Store the suspended card operation,
    # and form the product with the independent four-larva HP distribution.
    repl('actions','&& !o.turn && o.state.x[FORK]==0 {','''&& !o.turn
        && matches!(o.state.x[FORK],0|CINDER|PILLAGE_FORK|ON_KILL) {
        o.state.x[SPAWN_THEN]=o.state.x[FORK];''')
    repl('enemies','''    new_host(&mut m.state);
    m.state.x[FORK] = 0;''','''    new_host(&mut m.state);
    m.state.x[FORK] = core::mem::take(&mut m.state.x[SPAWN_THEN]);''')
    # Newborns already exist for the automatic Inferno charge at next turn
    # start, including when thorns killed the host on a fully blocked hit.
    repl('listeners','if z.x[FORK]==BROOD && z.x[382]!=0{','if z.x[FORK]==BROOD {')
    # Steam eruption enters a new phase without clearing the whole battle.
    repl('actions','''        z.x[E] += fallen;''','''        let fallen=fallen+u8::from(g.enemy==FALLS && s.x[PH]<6 && z.x[PH]==6);
        z.x[E] += fallen;''')
    # The old stack expires after side-end damage. A new stack is effective
    # immediately, including for damage on the acquisition turn.
    repl('enemies','    demise_tick(g, t);','''    let next_vapor=t.x[VAPOR];
    if g.enemy==SOUL { t.x[VAPOR]|=s.x[VAPOR]; }
    demise_tick(g, t);
    if g.enemy==SOUL { t.x[VAPOR]=next_vapor; }''')
    # Effects cannot be applied to a zero-HP owner. Leave prior awards alone.
    repl('health','    y[CLAY_SHIELD] += 3 * y[CLAY];','''    if y[MAX_LIFE]==0 || y[LIFE]>n {
        y[CLAY_SHIELD] += 3 * y[CLAY];
    }''')
    # Howl in the original deck obeys the same end-of-turn callback as a
    # generated Howl. EDGE describes generation, not the trigger condition.
    repl('effects','g.cards[k].kind == HOWL && !g.razor && z.x[EDGE] != 0',
         'g.cards[k].kind == HOWL && !g.razor')
    a['engine/health.rs']+="""
#[test]
fn howl_from_original_deck(){
    let mut g=Game::default();g.n=1;g.enemy=120;
    g.cards[0]=Card{kind:HOWL,up:0,hit:18,block:0,target:2,energy:3};
    let mut s=State::default();s.x[0]=13;s.h=one(0);
    assert_eq!(lose_card(&g,&mut s,0),0);
    assert_eq!(s.x[HOWL_WAIT],1);
    let m=end_turn(&g,s);
    assert!(m.state.won());
    assert_eq!((m.cost,m.state.x[HOWL_WAIT]),(0,0));
}
#[test]
fn clay_during_revive(){
    let mut t=State::default();
    t.x[MAX_LIFE]=80;t.x[CLAY]=1;t.x[LIFE]=8;t.x[LIZARD]=1;
    assert_eq!(pay(&mut t.x,8),8);
    assert_eq!((t.x[LIFE],t.x[CLAY_SHIELD]),(40,0));
    assert_eq!(pay(&mut t.x,7),7);
    assert_eq!(t.x[CLAY_SHIELD],3);
}
#[test]
fn phase_end_damage(){
    let mut g=Game::default();g.n=1;g.cards[0].kind=BECKON;g.enemy=SOUL;
    for (m,v,h,w) in [(3,0,43,1),(4,1,43,0),(1,0,35,0)]{
        let mut s=State::default();s.x[ROOM]=SOUL;
        s.x[0]=44;s.x[DOOMED]=9;s.x[PH]=m;s.x[VAPOR]=v;
        let y=end_turn(&g,s);
        assert_eq!((y.state.x[0],y.state.x[VAPOR]),(h,w));
    }
}
#[test]
fn newborns_on_blocked_death(){
    let mut g=Game::default();g.enemy=PHROG;g.n=1;g.cards[0].kind=INFECTION;
    let mut s=State::default();s.x[0]=1;s.x[THORNS]=3;s.x[PH]=1;
    s.x[INFERNO]=6;s.x[BURN]=1;s.x[LIFE]=73;s.x[MAX_LIFE]=80;
    set_guard(&mut s.x,11);
    let m=end_turn(&g,s);
    assert_eq!((m.cost,m.state.x[FORK],m.state.x[29]),(1,BROOD,6));
    for audit in [false,true] {
        let (d,z)=spawn_mass(&g,m,audit);
        assert_eq!(z.iter().map(|(_,w)|w).sum::<u64>(),d);
        assert_eq!(z.len(),120);
        for (q,_) in z { for i in 0..4 {assert!((12..=16).contains(&q.x[loc(HP,i)]));} }
    }
}
"""
    return a
def schema(f):
    g=compact.old.game(f)
    if g.enemy in (128,206)and 'GremlinHorn'in g.rel:
        g.x[77]=1
        g.init=(*g.init[:3],*g.x)
    if g.touch and g.enemy in (203,205):
        assert g.free_at+1==len(g.data)<16
        g.free_at=len(g.data)
    return g
def apply():
    compact.RULEDIR=OUT/TARGET
    live.BUILD=NEW
    opening.__globals__['game']=schema
    compact.install()
    mapping.install_mapping()
def service(tag):
    f=e.rules11.build
    types.FunctionType(f.__code__,dict(vars(e.rules11),verify=verify,revise=corrected,save=save,OUT=OUT))(tag)
def project(text):
    # Canonicalize only unknown draw order. Preserve public top/bottom
    # annotations until the same native draw/shuffle hook sweeps dead pins.
    key=' crate::blindfold::canonicalize_unknown_middle(&mut s.player);'
    return once(text,key,''' let top=s.player.pinned_top.clone();
 let bottom=s.player.pinned_bottom.clone();
'''+key+'''
 s.player.pinned_top=top;
 s.player.pinned_bottom=bottom;''')
def revised_stage():
    definition=pack.stage
    z=definition()
    k='crates/sts2-core/src/algebra9.rs'
    p=NEW/'rules'/k
    data=project(p.read_text()).encode()
    assert p.resolve()==p and NEW in p.parents and not (REPAIR/'freeze.json').exists()
    p.write_bytes(data)
    z['rules'][k]=digest(p)
    return z
def rebuild(tag):
    pack.BUILD=NEW;pack.SRC12=NEW/'source'
    pack.revised=corrected
    pack.save=lambda k,d:save(k.replace('unified/','repair/build/',1),d)
    types.FunctionType(pack.build.__code__,dict(vars(pack),stage=revised_stage))(tag)
def replay(tag,label):
    """First divergent transition only. Do not issue any new decisions."""
    import gaps12
    compact.RULEDIR=OUT/tag
    live.BUILD=NEW
    opening.__globals__['game']=schema
    compact.install()
    mapping.install_mapping()
    data=get('review.gz')
    todo={(r['group'],r['slot'])for r in data['rows']if r['status']=='gap' and r['codec']=='M'}
    items=[(g,it)for g,it in ordered()if (g,it['slot'])in todo]
    bun=api.p.bundle()if any(it['source']=='eb'for _,it in items)else None
    records={}
    with closing(api.pv.g.Probe('g3'))as probe,closing(Compact())as lab:
        for group,it in items:
            guard()
            slot=it['slot']
            x=get(f'physical/{group}/{slot}.gz')
            r=source(it,probe,bun)
            try:
                m=x['math']
                if len(m['paid'])<len(m['tape']):
                    assert len(m['paid'])+1==len(m['tape'])
                    actual=probe(**api.hdr(r['prefix']),init=True,actions=m['tape'])[-1]
                    lost=sum(max(0,h-j)for h,j in actual['paid'])
                    m=dict(m,paid=m['paid']+[lost])
                a,_=gaps12.locate(lab,r,m)
                if a['action']=='search-or-menu':
                    frames=probe(**api.hdr(r['prefix']),init=True,actions=x['math']['tape'])
                    if 'board'in frames[-1]:
                        f,=lab.p(**api.hdr(r['prefix']),init=True,history=True)
                        bars,g=opening(f,lab.u);assert not bars
                        s=g.init
                        for idx,mv in zip(x['math']['tape'],x['math']['codes'],strict=True):
                            nf,=lab.p(actions=[idx])
                            s,_,_,_=lab.advance(g,s,mv,lab.u,f['board']['hp'],nf,[0]*3)
                            f=nf
                        w.compare8(g,s,lab.u,f)
                    a['action']='matched'
            except Exception as ex:
                a=dict(action='failed',reason=traceback.format_exc()[-1050:])
            records[slot]=a;info(slot,a)
    save(f'repair/{label}.json',dict(service=digest(OUT/tag/'pin.json'),src=digest(__file__),records=records))
if __name__=='__main__':
    verify();locked()
    {'service':service,'build':rebuild,'replay':replay}[sys.argv[1]](*sys.argv[2:])
