"""Construct standalone offline research binaries without editing inherited sources."""
from tnenv import *
import build1 as b
from build1 import replace as patch
def code(p):return p.read_text('utf8')
def local(name):return code(HOME/'src'/(name+'.rs'))
def inherited():
    f=Z/'shareTree/experiment.rs'
    assert pin(f)==old('closed.json')['private']['shareTree/experiment.rs'][1]
    return code(f)
def engine(options):
    files={f.name:code(f) for f in b.eng.glob('*.rs')}
    if 'split' in options:
        s=files['events.rs']
        s=patch(s,'} else if s.x[61] != 0 {','} else if s.x[61] != 0 || matches!(enemy, PHROG|GARDEN) || s.x[57]>0 {')
        s=patch(s,'if self.live(&y) == 0 && !(i == 113 && j == 0) {','if self.live(&y) == 0 && !(i == 113 && j == 0) && !(i==PHROG && y.x[PH]<2) {')
        s=patch(s,'if i == 113 && j == 0 && q.x[0] == 0 {','''if i==PHROG && y.x[PH]<2 && j==0 && q.x[0]==0 {
                    assert!(count==1 && next.is_empty());
                    den=den.checked_mul(120).unwrap();
                    brood_shot(q,weight,reverse,&mut next);
                }else if i == 113 && j == 0 && q.x[0] == 0 {''')
        s=patch(s,'    (den, v)\n}', '''    if i==GARDEN{for (y,_) in &mut v{skittish(s,y)}}
    (den, v)
}''')
        s=patch(s,'|| (g.enemy == 113 && m.state.x[0] != 0)','|| (g.enemy == 113 && m.state.x[0] != 0) || matches!(g.enemy,PHROG|GARDEN)')
        files['events.rs']=s+'\n'+local('split')
        a=files['actions.rs']
        a=patch(a,'    if o.state.x[FORK] == BROOD {','''    if g.enemy==PHROG && s.x[PH]<2 && s.x[0]>0 && o.state.x[0]==0 && !o.turn && o.state.x[FORK]==0 {
        o.state.x[FORK]=BROOD;
    }
    if o.state.x[FORK] == BROOD {''')
        files['actions.rs']=a
    if 'beast' in options:
        files['lib.rs']+='\nmod beast;pub(crate) use beast::*;\n'
        files['beast.rs']=local('beast')
        s=files['enemies.rs']
        k='120..=123 => elite_intent(i, s),'
        s=patch(s,k,k+'\n        BEAST=>beast_attack(s),')
        k='120..=123 => elite_turn(g.enemy, y, m),'
        files['enemies.rs']=patch(s,k,k+'\n        BEAST=>beast_step(y,m),')
        s=files['position.rs']
        k='self.x[loc(HP, j)] = self.x[loc(HP, j)].saturating_sub(paid);'
        files['position.rs']=patch(s,k,'if j==0 && (self.x[ABOVE]!=0 || self.x[PLOW]!=0){high_hit(&mut self.x,paid)}else{'+k+'}')
        s=files['actions.rs']
        k='let mut m = apply_inner(g, s, act);'
        files['actions.rs']=patch(s,k,k+'\n    if s.x[RINGING]==1 && s.x[CHOICE]==0 && matches!(act,1..=64|88..=90|93|102..=117|120){m.state.x[RINGING]=2;}')
        s=files['menu.rs']
        s=patch(s,'if unplayable(c) || locked(g, s, c) {','if s.x[RINGING]==2 || unplayable(c) || locked(g, s, c) {')
        files['menu.rs']=patch(s,'if enabled {','if enabled && !(s.x[RINGING]==2 && matches!(a,1..=64|88..=90|93|102..=117|120)) {')
    if 'kin' in options:
        files['lib.rs']+='\nmod kin;pub(crate) use kin::*;\n'
        files['kin.rs']=local('kin')
        s=files['enemies.rs']
        k='120..=123 => elite_intent(i, s),'
        s=patch(s,k,k+'\n        KIN=>circle_attack(m,j),')
        k='120..=123 => elite_turn(g.enemy, y, m),'
        files['enemies.rs']=patch(s,k,k+'\n        KIN=>circle_step(y,m),')
        s=files['position.rs']
        k='defeated(&self.x)\n            || self.x[0]'
        files['position.rs']=patch(s,k,'defeated(&self.x) || (self.x[ROOM]==KIN && self.x[2]==0 && self.x[DEFER]==0)\n            || self.x[0]')
    if 'aqua' in options:
        files['lib.rs']+='\nmod aqua;pub(crate) use aqua::*;\n'
        files['aqua.rs']=local('aqua')
        s=files['enemies.rs']
        k='120..=123 => elite_intent(i, s),'
        s=patch(s,k,k+'\n        SOUL|VANTOM=>deep_attack(s,i),')
        k='120..=123 => elite_turn(g.enemy, y, m),'
        s=patch(s,k,k+'\n        SOUL|VANTOM=>tide(g,t,m),')
        k='incoming = resolve_hits(g, s, &mut out, incoming);'
        files['enemies.rs']=patch(s,k,'''if g.enemy==SOUL{
        out.cost=beckon_fees(g,&mut out.state);
        if defeated(&out.state.x){out.draw=0;return out}
    }
    '''+k)
        s=files['position.rs']
        k='let (paid, shield) = absorb(255, self.x[loc(SHIELD, j)], n);'
        s=patch(s,k,'let n=if self.x[ROOM]==SOUL && self.x[VAPOR]>0{n.min(1)}else{n};\n        '+k)
        k='let mut paid = 255 - paid;'
        files['position.rs']=patch(s,k,k+'\n        if self.x[ROOM]==VANTOM && paid>0 && self.x[SLICK]>0{paid=1;self.x[SLICK]-=1;}')
        files['api.rs']=patch(files['api.rs'],'INJURY..=DOOR8','INJURY..=BECKON')
        files['actions.rs']=patch(files['actions.rs'],'DOOR8 => (),','DOOR8|BECKON => (),')
        files['effects.rs']=patch(files['effects.rs'],'|| c.kind == INFECTION','|| c.kind == INFECTION || c.kind==WOUND')
        files['menu.rs']=patch(files['menu.rs'],'INFECTION | INJURY','INFECTION | WOUND | INJURY')
        files['listeners.rs']=patch(files['listeners.rs'],'| INJURY','| INJURY | WOUND | BECKON')
        files['redraw.rs']=patch(files['redraw.rs'],'| INFECTION','| INFECTION | WOUND')
    if 'sleep' in options:
        files['lib.rs']+='\nmod sleep;pub(crate) use sleep::*;\n'
        files['sleep.rs']=local('sleep')
        s=files['enemies.rs']
        k='120..=123 => elite_intent(i, s),'
        s=patch(s,k,k+'\n        MATRON=>matron(s),')
        k='120..=123 => elite_turn(g.enemy, y, m),'
        files['enemies.rs']=patch(s,k,k+'\n        MATRON=>sleep_cycle(y,m),')
        s=files['position.rs']
        k='self.x[loc(SHIELD, j)] = shield;'
        files['position.rs']=patch(s,k,k+'\n        if self.x[ROOM]==MATRON && paid>0 && self.x[PH]<3{self.x[PH]=3;}')
        s=files['actions.rs']
        k='    let frail = (g.enemy == 18'
        s=patch(s,k,'    let shield=shield.saturating_sub(siphon(&s.x));\n'+k)
        k='        if s.x[TRIPLE_HIT] != 0 &&'
        s=patch(s,k,'        raw=raw.saturating_sub(siphon(&s.x) as u16);\n'+k)
        k='let value = 5 + 2 * c.up + s.x[DEX];'
        s=patch(s,k,'let value = (5 + 2 * c.up + s.x[DEX]).saturating_sub(siphon(&s.x));')
        k=' as u16 + s.x[DEX] as u16;'
        files['actions.rs']=patch(s,k,k+'\n                let n=n.saturating_sub(siphon(&s.x) as u16);')
        s=files['events.rs']
        k='        if nib == 2 {'
        files['events.rs']=patch(s,k,'        base=base.saturating_sub(siphon(&s.x) as u16);\n'+k)
        s=files['effects.rs']
        k='(base + s.x[STR] as u16) * pct'
        s=patch(s,k,'(base + s.x[STR] as u16).saturating_sub(siphon(&s.x) as u16) * pct')
        k='let block = 5 + 2 * c.up + z.x[DEX];'
        files['effects.rs']=patch(s,k,'let block = (5 + 2 * c.up + z.x[DEX]).saturating_sub(siphon(&z.x));')
    if 'falls' in options:
        files['lib.rs']+='\nmod falls;pub(crate) use falls::*;\n'
        files['falls.rs']=local('falls')
        s=files['enemies.rs']
        k='120..=123 => elite_intent(i, s),'
        s=patch(s,k,k+'\n        FALLS=>falls(s),')
        k='120..=123 => elite_turn(g.enemy, y, m),'
        files['enemies.rs']=patch(s,k,k+'\n        FALLS=>eruption(y,m),')
        s=files['position.rs']
        k='if j==0 && (self.x[ABOVE]'
        files['position.rs']=patch(s,k,'if j==0 && self.x[ROOM]==FALLS{interrupt(&mut self.x,paid)}else '+k)
    if 'steam' in options:
        # Revival removes vulnerability immediately, even between two
        # pulses of the same targeted attack. Do not hold the initial
        # multiplier on the post-revival damage counter.
        assert 'falls' in options
        s=files['actions.rs']
        s=patch(s,'let score = |mul: u32| {','let score = |mul: u32,vul:u32| {')
        s=patch(s,'let hit = score(mul);','let hit = score(mul,vul);')
        s=patch(s,'let damage = if done >= shrink_pulses {','''let damage = if g.enemy==FALLS && z.x[PH]>=6 && z.x[VUL]==0 && vul==3{
                    score(mul,2)
                }else if done >= shrink_pulses {''')
        files['actions.rs']=patch(s,'score(if s.x[PW] > 0 { 75 } else { 100 })','score(if s.x[PW] > 0 { 75 } else { 100 },vul)')
    if 'chain' in options:
        s=files['effects.rs']
        # Replaying a simple attack does not add an exhausted instance.
        # Keep the older assertion on all other types.
        k='s.x[ASH] == 0 || s.x[STEW] != 0 && has_strike(s, k)'
        files['effects.rs']=patch(s,k,k+' || matches!(c.kind,0|2|12|13|14|19|27|48|DAGGER)')
        s=files['health.rs']
        k='    take_damage(o, &mut shield, other);'
        files['health.rs']=patch(s,k,'''    if g.enemy==PHROG && other>0{
        assert_eq!(s.x[GRIP],0);
        for _ in 0..other/3{
            let prior=o.state;
            let was=o.cost;
            take_damage(o,&mut shield,3);
            if defeated(&o.state.x){return raw}
            if was!=o.cost{
                burn(&mut o.state);
                finish_damage(g,prior,&mut o.state);
                if o.state.won(){return raw}
            }
        }
    }else{take_damage(o,&mut shield,other)}''')
    if 'burst' in options:
        s=files['position.rs']
        files['position.rs']=patch(s,'if self.x[SHELL] > 0 {','if self.x[SHELL] > 0 && j==0 {')
        s=files['enemies.rs']
        a=s.index('    before_hand(g, t);')
        stop=s.index('    if out.intents != 0',a)
        k='finish_damage(g, prior, t);'
        z=s[a:stop];assert z.count(k)==3
        z=z.replace(k,k+'''
        if g.enemy==PHROG && t.x[PH]<2 && t.x[0]==0 && !defeated(&t.x){
            t.x[FORK]=BROOD;
        }''')
        files['enemies.rs']=s[:a]+z+s[stop:]
    if 'hatch' in options:
        # A status hit before enemy activation can destroy the host. The
        # interrupted host never attacks. All four newborns consume Stun on
        # this enemy side. In this restricted interaction, later pulses are
        # uniform and commute with the HP permutation and independent deal.
        s=files['health.rs']
        k='                finish_damage(g,prior,&mut o.state);'
        files['health.rs']=patch(s,k,k+'''
                if prior.x[PH]<2 && prior.x[0]>0 && o.state.x[0]==0{
                    o.state.x[PH]=2;
                    o.state.x[FORK]=BROOD;
                    o.state.x[382]=1;
                }''')
        s=files['listeners.rs']
        k='pub(crate) fn burn(z: &mut State) {'
        files['listeners.rs']=patch(s,k,k+'''
    if z.x[FORK]==BROOD && z.x[382]!=0{
        z.x[29]=z.x[29].saturating_add(z.x[INFERNO]);return
    }''')
        s=files['enemies.rs']
        k='    m.state.x[PH] = 2;'
        s=patch(s,k,'''    if m.state.x[382]!=0{
        assert_eq!(m.state.x[PH],3);
        m.state.x[382]=0;
    }else{m.state.x[PH]=2;}''')
        k='        let mut joined = Vec::with_capacity(all.len());'
        s=patch(s,k,k+'\n        let mut index=std::collections::HashMap::<State,usize>::new();')
        k='            merge(&mut joined, y, w)'
        files['enemies.rs']=patch(s,k,'''            let ix=*index.entry(y).or_insert_with(||{
                joined.push((y,0u64));joined.len()-1
            });
            joined[ix].1+=w;''')
    if 'market' in options:
        import market
        market.patch_engine(files,local('market'))
    if 'order' in options:
        files['lib.rs']+='\nmod ordered;pub(crate) use ordered::*;\n'
        files['ordered.rs']=local('ordered')
        s=files['actions.rs']
        k='pub fn play(g: &Game, s: State, act: u8) -> Move {'
        s=patch(s,k,k+'''
    let mut m=unordered_action(g,s,act);
    if s.x[ROOM]==200 && s.x[LENGTH]!=0{refresh(g,&s,&mut m.state)}
    m
}
fn unordered_action(g:&Game,s:State,act:u8)->Move{''')
        k='DOOR8|BECKON => (),'
        files['actions.rs']=patch(s,k,k+'\n        DUAL=>copy_first(z,1+c.up),')
        files['api.rs']=patch(files['api.rs'],'INJURY..=BECKON','INJURY..=DUAL')
        files['tickets.rs']=patch(files['tickets.rs'],'if m.draw == 0','if (x[ROOM]==200 && x[LENGTH]!=0) || m.draw == 0')
        s=files['dealing.rs']
        k='            v.push((x, r.3 * phase_mass(g.enemy, m.intents, phase)))'
        s=patch(s,k,'''            let w=r.3*phase_mass(g.enemy,m.intents,phase);
            if s.x[ROOM]==200 && s.x[LENGTH]!=0 {
                visible_deal(g,m.state,s,n,x,w,physical_slots,&mut v)
            }else{v.push((x,w))}''')
        k='    let den = deal.den * phase_sum(g.enemy, m.intents);'
        files['dealing.rs']=patch(s,k,k+'''
    let den=if s.x[ROOM]==200 && s.x[LENGTH]!=0 {den.checked_mul(order_den(n)).unwrap()}else{den};''')
        files['ordered.rs']=patch(files['ordered.rs'],'s.x[LENGTH]=1;s.x[0]=32;', 's.x[LENGTH]=1;s.x[ROOM]=200;s.x[0]=32;')
    if "visit" in options:
        import visitors
        visitors.extend(files,local)
    if 'ferry' in options:
        import lastgate
        lastgate.engine(files)
    if 'capsule' in options:
        import capsule
        capsule.engine(files)
    if 'pass' in options:
        import passport
        passport.engine(files)
    if 'nested'in options:
        files['chain_draw.rs']=local('chain_draw')
        if 'tide'in options:
            import crest
            crest.engine(files,local)
        if 'bane'in options:
            import bane
            bane.engine(files,local)
        if 'latch'in options:
            import latch
            latch.engine(files)
        if 'slick'in options:
            s=files['position.rs']
            s=patch(s,'self.x[ROOM]==VANTOM && paid>0','j==0 && self.x[0]!=0 && self.x[ROOM]==VANTOM && paid>0')
            files['position.rs']=patch(s,'self.x[ROOM]==MATRON && paid>0','j==0 && self.x[0]!=0 && self.x[ROOM]==MATRON && paid>0')
            files['aqua.rs']+="""
#[test]
fn one_real_target(){
    let mut s=State::default();s.x[ROOM]=VANTOM;
    s.x[0]=181;s.x[SLICK]=7;s.x[INFERNO]=6;
    burn(&mut s);
    assert_eq!((s.x[0],s.x[SLICK]),(180,6));
}
"""
        files['lib.rs']+='\nmod chain_draw;\n'
        k='    if s.x[AUTOSTRIKE] > 0 {\n        return Some(draw_one(g, m, verify));'
        files['powers.rs']=patch(files['powers.rs'],k,'''    if s.x[AUTOSTRIKE]>0 && restricted(&s) && g.enemy==BEAST {
        return Some(crate::chain_draw::sequence(g,m,verify))
    }
'''+k)
        k='    if x[AUTOSTRIKE] == 0'
        files['powers.rs']=patch(files['powers.rs'],k,k+' || (restricted(&m.state)&&g.enemy==BEAST)')
    if "por" in options:
        import treehost
        treehost.library(files,local)
    if 'pair' in options:
        import pair2
        pair2.engine(files,local)
    if 'lease' in options:
        import lease2
        lease2.engine(files,local)
    if 'stitch'in options:
        import stitch2
        stitch2.engine(files,local)
    if 'forge' in options:
        import forge2
        forge2.engine(files,local)
    if 'hang' in options:
        import hang2
        hang2.engine(files,local)
    if 'dense' in options:
        import dense2
        dense2.engine(files,local)
    if 'slowqueue' in options:
        import slowqueue2
        slowqueue2.engine(files,local)
    if 'mixed' in options:
        import mixed2
        mixed2.engine(files,local)
    if 'extra' in options:
        import extra2
        extra2.engine(files,local)
    if 'wide' in options:
        import wide2
        wide2.engine(files,local)
        if 'short' in options:wide2.short(files,local)
    if 'strata' in options:
        import strata2
        strata2.engine(files,local)
    if 'arcing' in options:
        import arcing2
        arcing2.engine(files,local)
    if 'brood' in options:
        import brood2
        brood2.engine(files,local)
    if 'clock' in options:
        import extendwide
        extendwide.engine(files,local)
    if 'scatter' in options:
        import scatter2
        scatter2.engine(files,local)
    if 'rush' in options:
        import rush2
        rush2.engine(files,local)
    if 'hello' in options:
        import hello2
        hello2.engine(files,local)
    if 'acid' in options:
        import acid2
        acid2.engine(files,local)
    if 'stoke' in options:
        import stoke2
        stoke2.engine(files,local)
    if 'second' in options:
        import secondfire
        secondfire.engine(files,local)
    if 'bird' in options:
        import bird2
        bird2.engine(files,local)
    if 'hx' in options:
        import morehello
        morehello.engine(files,local)
    if 'hn' in options:
        import plainhello
        plainhello.engine(files,local)
    if 'hnrat' in options:
        import hnrat
        hnrat.engine(files,local)
    if 'jn' in options:
        import jn2
        jn2.engine(files,local)
    return files
def host(options):
    v=inherited()
    v=patch(v,'assert_eq!(initial.x[121],0);','assert!(initial.x[121]==0 || initial.x[120]>0);')
    # Preserve the old inference path only on the training domain.
    v=patch(v,'a[..40].copy_from_slice(&begin(&g,&initial));','if !physical(&g,&initial){a[..40].copy_from_slice(&begin(&g,&initial));}')
    v=patch(v,'impl Net {',local('finite')+'\nimpl Net {')
    k='fn bill(&self, g: &Game, f: Front) -> i64 {'
    v=patch(v,k,k+'\n        if physical(g,&f.m.state){return public_leaf(g,f)}')
    # A fatal transition is terminal but never certifies a winning plan.
    v=patch(v,'if m.state.won() {\n                let v = offer','if loss(&m.state) {\n                self.queue.push(offer(g,&self.root,f,self.style));\n            } else if m.state.won() {\n                let v = offer')
    v=patch(v,'if r.m.state.won() {','if r.m.state.won() && !loss(&r.m.state) {')
    v=patch(v,'HP.iter().map(|&k| s.x[k] as i32).sum()','HP.iter().map(|&k| s.x[k] as i32).sum::<i32>()+i32::from(s.x[374])')
    if 'market' in options:
        import market
        v=market.patch_host(v)
    if "por" in options:
        import treehost
        v=treehost.extend(v,local,options)
    if 'capsule' in options:
        import capsule
        v=capsule.host(v)
    if 'limit' in options:
        k='                let now=Instant::now();\n                // A uses'
        v=patch(v,k,'''                if self.cfg.mode>=6 && g.enemy==201 && h.m.state.x[162]!=0 && h.m.draw>=3 && self.stop<320_000_000{
                    self.z.miss=6;self.z.law+=inner;
                    self.z.prep+=time.elapsed().as_nanos()-inner;return None
                }
'''+k)
    if 'bough' in options:
        import bough
        v=bough.apply(v,local)
    if 'witness' in options:
        import witness
        v=witness.apply(v,local)
    if 'diary' in options:
        import diary
        v=diary.apply(v,local)
    if 'reeval' in options:
        import reeval2
        v=reeval2.apply(v,local)
    if 'pickup' in options:
        k='        q.emit(at.elapsed().as_nanos(),cmd!="grove");'
        v=patch(v,k,k+"""
        if cfg.flags&256!=0{
            let n:usize=num(x);
            for _ in 0..n{
                let k:usize=num(x);
                let c=&q.states[k];
                let (path,len,paid)=if c.next==NIL{(0,0,0)}else{let f=q.through[c.next];(f.path,f.len,f.spent)};
                println!("K2 {k} {} {path} {len} {paid} {}",c.route,write_state(c.s));
            }
        }""")
    if 'horizon' in options:
        import horizon2
        v=horizon2.apply(v,local)
    if 'offerkey' in options:
        v=patch(v,'for k in [0,8,16,24,32,56,64,112,120,152,232,280,376]{','for k in [0,8,16,24,32,56,64,112,120,136,152,232,280,376]{')
    if 'pair' in options:
        import pair2
        v=pair2.host(v)
    if 'postcommit' in options:
        key='pub(super) fn execute(){'
        v=patch(v,key,local('postcommit')+'\n'+key)
        key='            "value"=>investigate(&g,initial,&net,&mut x),'
        v=patch(v,key,key+'\n            "step2"=>postcommit(&g,initial,&mut x),')
    if 'pause' in options:
        import pause2
        v=pause2.apply(v,local)
    if 'pivot' in options:
        import pivot2
        v=pivot2.apply(v)
    if 'burden' in options:
        import burden2
        v=burden2.apply(v,local)
    if 'pressure' in options:
        import latchdraw
        v=latchdraw.apply(v)
    if 'wide' in options:
        import wide2
        v=wide2.host(v)
        if 'short' in options:v=wide2.short_host(v)
    if 'balance' in options:
        import balance2
        v=balance2.apply(v,local)
    if 'brood' in options:
        import brood2
        v=brood2.host(v)
    if 'scatter' in options:
        import scatter2
        v=scatter2.wire(v)
    if 'hello' in options:
        import hello2
        v=hello2.host(v)
        if 'hn' in options:
            import plainhello
            v=plainhello.host(v)
            if 'hnrat' in options:
                import hnrat
                v=hnrat.host(v)
    if 'acid' in options:
        import acid2
        v=acid2.host(v)
    if 'dose' in options:
        import dose2
        v=dose2.host(v,local)
    if 'packed' in options:
        import packedacid
        v=packedacid.host(v,local)
    if 'stoke' in options:
        import stoke2
        v=stoke2.host(v,local)
    if 'second' in options:
        import secondfire
        v=secondfire.host(v)
    if 'allfire' in options:
        import scanfire
        v=scanfire.host(v)
    return v
DRIVER=HOME.parent/'combat-solve-8/driver/src/main.rs'
def build(label,options):
    guard()
    assert label.isalnum() and (not options or all(s.isalnum() for s in options))
    d=OUT/label
    src=d/'engine'
    src.mkdir(parents=True)
    files=engine(options)
    for key,s in files.items():save(src/key,s.encode())
    v=host(options)
    save(d/'experiment.rs',v.encode())
    b.compile_one(d,'library',['--crate-type=rlib','--crate-name','combat_math_engine','--cfg','feature="meter"',src/'lib.rs'])
    args=['--extern','combat_math_engine=libcombat_math_engine.rlib']
    b.compile_one(d,'full',['--cfg','full',*args,'experiment.rs','-o','full.exe'])
    driver=DRIVER
    if 'market' in options:
        import market
        driver=d/'driver/main.rs'
        for path in sorted(DRIVER.parent.glob('*.rs')):
            s=code(path)
            if path==DRIVER:s=market.patch_driver(s)
            if path==DRIVER and 'shelter' in options:
                k='    if cmd == "observed" {'
                s=patch(s,k,local('shelter')+'\n'+k)
            if path==DRIVER and 'hang' in options:
                import hang2
                s=hang2.driver(s)
            if path==DRIVER and 'giftlog' in options:
                k='for (q,w) in v{t.push_str(&format!(" {} {w}",q.x[136]))}'
                s=patch(s,k,'''for (q,w) in v{
            let id=if s.x[377]==204 && s.x[381]>>4==14 && s.x[136]>0{q.x[382]}else{q.x[136]};
            t.push_str(&format!(" {} {w}",id));
        }''')
            if path==DRIVER and 'scatter' in options:
                import scatter2
                s=scatter2.wire(s)
            if path==DRIVER and 'hello' in options:
                import hello2
                s=hello2.wire(s)
                if 'hn' in options:
                    import plainhello
                    s=plainhello.host(s)
            if path==DRIVER and 'acid' in options:
                import acid2
                s=acid2.driver(s)
            if path==DRIVER and 'stoke' in options:
                import stoke2
                s=stoke2.driver(s)
            save(driver.parent/path.name,s.encode())
    if 'audit' in options:b.compile_one(d,'service',[*args,driver,'-o','service.exe'])
    if 'tests' in options:
        b.compile_one(d,'tests',['--test','--crate-name','combat_math_engine','--cfg','feature="meter"',src/'lib.rs','-o','tests.exe'])
        q=subprocess.run([d/'tests.exe','--test-threads=2']+(['hello_'] if 'hello'in options else ['wide_'] if 'wide'in options else []),cwd=d,stdout=-1,stderr=-2)
        save(d/'tests.txt',q.stdout)
        print(q.stdout.decode(errors='replace')[-480:])
        q.check_returncode()
    manifest=dict(binary=pin(d/'full.exe'),service=pin(d/'service.exe') if 'audit' in options else None,
                  lib={k:sha(s.encode()) for k,s in files.items()},source=sha(v.encode()),driver={x.name:pin(x) for x in DRIVER.parent.glob('*.rs')},
                  control={x.name:pin(x) for x in [*sorted((HOME/'src').glob('*.rs')),HOME/'make2.py']},tags=options)
    print(label,save(d/'build.json',manifest))
if __name__=='__main__':build(sys.argv[1],sys.argv[2:])
