// Public combat state. A byte per equivalence class, no order in unknown zones.
type Bag=u128;
const TYPES:usize=16;
fn count(b:Bag,k:usize)->u8{(b>>(8*k))as u8}
fn one(k:usize)->Bag{1u128<<(8*k)}
fn size(mut b:Bag)->u8{
    let mut n=0;
    while b!=0{n+=b as u8;b>>=8} n
}
fn take(b:&mut Bag,k:usize){assert!(count(*b,k)>0);*b-=one(k)}
fn add(b:&mut Bag,k:usize){assert!(count(*b,k)<240);*b+=one(k)}
// Keep the wire codes for the first three lanes. Lane four occupies
// bytes 57..61. Its medium slime can have an independent attack phase.
const STEW:usize=62;
const LEAF_M:usize=63;
fn loc(base:usize,j:usize)->usize{
    if j<3{base+j}else{assert_eq!(j,3);match base{HP=>57,SHIELD=>58,VUL=>59,WEAK=>60,SLIME=>61,_=>unreachable!()}}
}
const HP:usize=0;
const SHIELD:usize=3;
const VUL:usize=6;
const WEAK:usize=9;
const PH:usize=12;
const BOOST:usize=13;
const GATE:usize=14;   // Artifact, or public flag for a spent roar
const PW:usize=15;
const PV:usize=16;
const STR:usize=17;
const E:usize=18;
const D:usize=19;
const USED:usize=20;
const KEEP:usize=21;
const NO_DRAW:usize=22;
const TOP:usize=23;
// The first card to draw is at TOP. The rest retain their known order.
const TAIL:usize=53;
fn push_top(s:&mut State,k:usize){
    assert_eq!(s.x[TAIL+3],0);
    s.x.copy_within(TAIL..TAIL+3,TAIL+1);
    s.x[TAIL]=s.x[TOP];s.x[TOP]=1+k as u8;
}
fn pop_top(s:&mut State){
    s.x[TOP]=s.x[TAIL];
    s.x.copy_within(TAIL+1..TAIL+4,TAIL);
    s.x[TAIL+3]=0;
}
const CHOICE:usize=24;
const RAMP:usize=25;
const POT:usize=26;
const WAIT:usize=27;
const SLIME:usize=28;
const KEYS:usize=160;
const PUZZLE:usize=139;
const PAPER_PHROG:usize=140;
const DARK:usize=68;
const RIPPLE:usize=69;
const GRIP:usize=70;
const NEXT_FREE:usize=71;
const BRACE:usize=72;
const PAPER:usize=73;
fn exhaust_draw(z:&mut State)->u8{
    if z.x[ASH]>0{z.x[ASH]+=1}
    if z.x[PAPER]==0{return 0}
    z.x[PAPER]+=1;
    if z.x[PAPER]>5{z.x[PAPER]=1;return 1}0
}
const THROW:u8=13;
fn dark(z:&mut State){
    if z.x[DARK]>0{
        if let Some(j)=(0..4).filter(|&j|z.x[loc(HP,j)]>0).min_by_key(|&j|z.x[loc(HP,j)]){
            z.hit(j,z.x[DARK].saturating_mul(6))
        }
    }
    z.x[DARK]=1
}
fn after_throw(z:&mut State){
    if z.x[CHOICE]==THROW&&size(z.h)<=1{
        z.x[D]+=z.x[RAGE];fan(z);
        z.r+=z.h;z.h=0;
        add(&mut z.r,z.x[WAIT]as usize-1);
        z.x[WAIT]=0;z.x[CHOICE]=0
    }
}
const ORICHALCUM:usize=48;
const TANGLED:usize=49;
const INFERNO:usize=50;
const BURN:usize=51;
fn ethereal(c:Card)->bool{matches!(c.kind,3|33|36)}
fn spines(m:u8,j:usize)->bool{(m as usize+2*j)%3==1}
fn slime_attack(s:State,j:usize)->u8{
    let m=s.x[PH];
    match s.x[loc(SLIME,j)]{
        1=>5,2=>if m&1==0{0}else{4},
        3=>if s.x[61]!=0{9*s.x[LEAF_M]}else if m<2{0}else{9},4=>if m<2{0}else{12},
        _=>unreachable!()
    }
}
fn slime_move(g:&Game,s:&mut State)->u8{
    let m=s.x[PH];let leaf=(m&1)^1;
    let mut growth=0;let mut twig=false;
    for j in 0..4{
        if s.x[loc(HP,j)]==0{continue}
        match s.x[loc(SLIME,j)]{
            1=>(),2=>if m&1==0{growth+=1},
            3=>if if s.x[61]!=0{s.x[LEAF_M]==0}else{m<2} {growth+=2},
            4=>{twig=true;if m<2{growth+=1}},
            _=>unreachable!()
        }
    }
    let k=(0..g.n).find(|&j|g.cards[j].kind==25).unwrap();
    for _ in 0..growth{add(&mut s.r,k)}
    if s.x[61]!=0{s.x[LEAF_M]^=1}
    s.x[PH]=leaf+if m<2{2}else{0};
    if twig&&m/2==1{(1<<leaf)|(1<<(leaf+4))}else{0}
}
#[derive(Clone,Copy,Eq,PartialEq,Hash,Debug)]
struct State{h:Bag,b:Bag,r:Bag,x:[u8;KEYS]}
impl State{
    fn won(&self)->bool{if self.x[REFLECTED]!=0{return false}defeated(&self.x)||self.x[0]==0&&self.x[1]==0&&self.x[2]==0&&self.x[57]==0&&!matches!(self.x[FORK],SURPRISE|BROOD)&&self.x[DEFER]==0}
    fn hit(&mut self,j:usize,n:u8){
        let mut paid=n.saturating_sub(self.x[loc(SHIELD,j)]);
        if paid>0&&self.x[SLIP]&(1<<j)!=0{self.x[SLIP]&=!(1<<j);paid=1}
        if self.x[SHELL]>0{paid=paid.min(self.x[SHELL]-1);self.x[SHELL]-=paid}
        self.x[loc(SHIELD,j)]=self.x[loc(SHIELD,j)].saturating_sub(n);
        self.x[loc(HP,j)]=self.x[loc(HP,j)].saturating_sub(paid);
        if self.x[SHRIEK]!=0 && self.x[0]<=self.x[SHRIEK]&&self.x[0]!=0{
            self.x[SHRIEK]=0;self.x[PH]=2
        }
        if self.x[loc(HP,j)]==0{
            self.x[loc(SHIELD,j)]=0;self.x[loc(VUL,j)]=0;self.x[loc(WEAK,j)]=0;
        }
    }
}
#[derive(Clone,Copy,Default,Debug)]
struct Card{kind:u8,up:u8,energy:u8,hit:u8,block:u8,target:u8}
#[derive(Default)]
struct Game{enemy:u8,n:usize,cards:[Card;TYPES],strikes:u8,razor:bool,plus:[Card;TYPES],bins:[u8;TYPES]}
#[derive(Clone,Copy,Debug)]
struct Move{state:State,cost:u8,draw:u8,after:usize,intents:u8,turn:bool}
impl Move{
    fn new(s:State)->Self{Self{state:s,cost:0,draw:0,after:TYPES,intents:0,turn:false}}
}
fn intent_damage(i:u8,s:State,j:usize)->(u8,u8){
    if s.x[loc(HP,j)]==0{return (0,0)}
    let m=s.x[PH]as usize;let k=s.x[BOOST];
    let pair=match i{
        0=>[(0,0),(8+k,1),(8+k,1),(6+k,2)][m],
        4=>[(5,2),(16,1),(0,0)][m],
        7=>if j==0{[(7+k,1),(0,0),(13+k,1)][m]}else{[(0,0),(16+k,1),(7+k,1)][m]},
        19=>if j==0{if m==0{(0,0)}else{(9+2*m as u8,1)}}else{
            let u=2*(m/3)as u8;[(13+u,1),(2+u,4),(0,0)][m%3]
        },
        18=>[(0,0),(6,2),(16,1)][m],
        100=>if m==1{(0,0)}else{(6+k,1)},
        101=>[(13+k,1),(7+k,1),(0,0)][m],
        102=>[(13+k,1),(2+k,4),(0,0)][m],
        103=>[(0,0),(8,1),(14,1)][m],
        104=>([9,12,7][m]+k,1),
        105=>[(0,0),(4,3),(8,1)][(m+2*j)%3],
        106=>(slime_attack(s,j),1),
        119=>ink_attack(s,j),
        118=>if m==0||j==1{(0,0)}else{(k+if m==3{16}else{9},1)},
        117|129=>if j==0{((if i==129{9}else{12})*(s.x[PH]/3),1)}else{[(0,0),(9,1),(12,1)][m%3]},
        107..=116=>new_attack(i,s,j),
        PHROG=>worm_attack(s,j),
        STALKER|CLAM|GARDEN=>dock_damage(i,m as u8,k,j),
        124=>if m==0{(0,0)}else if j==0{(9+2*m as u8,1)}else{(3+6*(m as u8-1),1)},
        120..=123=>elite_intent(i,s),
        _=>unreachable!()
    };
    let pair=if pair.0!=0&&matches!(i,107|101|4|7|100|0|105|106|111|114|124|117|129){(pair.0+s.x[FOE_STR+j],pair.1)}else{pair};
    let mult=(if s.x[loc(WEAK,j)]>0{3}else{4})*(if s.x[PV]>0{3}else{2});
    let scale=if s.x[GIANT]!=0&&s.x[loc(VUL,j)]!=0{16}else{8};
    ((pair.0.saturating_sub(s.x[DRAIN+j])as u16*mult/scale)as u8,pair.1)
}
fn end_turn(g:&Game,mut s:State)->Move{
    if g.enemy==122{s.x[SHELL]=21}
    // Arm at the start of turn end, before any block grants, in either inventory order.
    if s.x[ORICHALCUM]>0&&s.x[D]==0{s.x[D]=6}
    if s.x[PLATE]>0{s.x[D]+=s.x[PLATE];s.x[PLATE]-=1}
    if s.x[RIPPLE]==1{s.x[D]+=4}
    if s.x[RIPPLE]==2{s.x[RIPPLE]=1}
    if s.x[DARK]!=0{s.x[DARK]=s.x[DARK].saturating_add(1)}
    if s.x[PAIN]>0{
        for k in 0..g.n{if ghosted(g.cards[k],s,k){s.x[D]+=s.x[PAIN]*count(s.h,k)}}
    }
    let mut out=Move::new(s);out.turn=true;out.draw=5;
    if s.x[CLARITY]>0{out.draw+=1;out.state.x[CLARITY]-=1}
    if s.x[PENDULUM]!=0{
        out.state.x[PENDULUM]=1+s.x[PENDULUM]%3;
        if out.state.x[PENDULUM]==1{out.draw+=1}
    }
    if s.x[STAMPEDE]==2{out.state.x[STAMPEDE]=1}
    let mut incoming=s.x[GRIP]as u16;
    if g.enemy==PHROG{
        let k=(0..g.n).find(|&a|g.cards[a].kind==INFECTION).unwrap();
        incoming+=3*count(s.h,k)as u16
    }
    for j in 0..4{let (hit,n)=intent_damage(g.enemy,s,j);incoming+=hit as u16*n as u16}
    out.cost=incoming.saturating_sub(armor(&s.x)).try_into().unwrap();
    injury_count(s,g.enemy,&mut out.state);
    if s.x[MAX_LIFE]>0{life_turn(g,s,&mut out)}
    thorns(s,&mut out,g.enemy);
    if g.enemy==110{collapse(g,&mut out.state)}
    out.state.x[HEAT]=0;
    let pet=out.cost.min(s.x[PET]);
    out.cost-=pet;out.state.x[PET]-=pet;
    if out.state.won(){out.draw=0;return out}
    if out.state.x[PUZZLE]>0&&out.cost>0{out.draw+=3;out.state.x[PUZZLE]=0}
    let t=&mut out.state;
    for k in 0..g.n{if ghosted(g.cards[k],*t,k){
        for _ in 0..count(t.h,k){
            take(&mut t.h,k);out.draw+=exhaust_draw(t)
        }
    }}
    if t.x[KEEP]==0{
        t.r+=t.h;
        let stay=(0..g.n).filter(|&k|g.cards[k].kind==SLEEP).map(|k|one(k)*count(t.h,k)as u128).sum::<u128>();
        t.r-=stay;t.h=stay
    }

    let y=&mut t.x;
    settle(y);y[E]=3;start_guard(y,incoming);y[USED]=0;y[NO_DRAW]=0;y[KEEP]=y[KEEP].saturating_sub(1);y[DUPLICATE]=0;
    for j in 0..4{
        y[DRAIN+j]=0;
        y[loc(SHIELD,j)]=0;
        y[loc(VUL,j)]=y[loc(VUL,j)].saturating_sub(1);
        y[loc(WEAK,j)]=y[loc(WEAK,j)].saturating_sub(1);
    }
    y[PW]=y[PW].saturating_sub(1);y[PV]=y[PV].saturating_sub(1);
    late_start(y);
    y[E]+=y[BONUS_ENERGY];y[STR]+=y[FORM];
    if y[CLEAT]!=0{y[CLEAT]=0;y[D]+=14}
    if y[FLOWER]>0{
        y[FLOWER]=1+y[FLOWER]%3;
        if y[FLOWER]==1{y[E]+=1}
    }
    let m=y[PH];y[PH]=(m+1)%3;
    match g.enemy{
        0=>{y[PH]=1+(m%3);if m!=3{y[BOOST]+=2}},
        4=>{
            if m==2{y[PV]=3;y[GATE]=1}
            out.intents=(if y[GATE]>0{3}else{7})&!(1<<m);
        },
        7=>{
            if m==1{y[BOOST]+=3}
            if m==0&&y[0]!=0{y[SHIELD]=6}
            if m==2&&y[1]!=0{y[SHIELD+1]=6}
        },
        19=>{y[PH]=m+1;if m%3==2&&y[1]>0{y[SHIELD+1]=8}},
        18=>if m==0{y[SHIELD]=10},
        100=>if m==1{y[BOOST]+=7},
        101=>if m==1{y[SHIELD]=6}else if m==2{y[BOOST]+=3},
        102=>if m==2{y[BOOST]+=2;y[SHIELD]=8},
        103=>y[PH]=if m==1{2}else{1},
        106=>{y[PH]=m;out.intents=slime_move(g,t)},
        105=>(),
        114=>out.intents=spores(y,m),
        119=>out.intents=ink_turn(y),
        118=>out.intents=mist(g,t,m),
        117|129=>out.intents=twigs_and_spores(g,t,m),
        115|116=>{
            let lane=if g.enemy==116{if y[0]>0{y[BOOST]+=2}1}else{2};
            y[PH]=0;
            if y[lane]!=0{
                if m==0{y[GRIP]+=3;out.intents=6}
                if m==1{y[SHIELD+lane]=5}
            }
        },
        PHROG=>next_brood(g,t,m),
        STALKER|CLAM|GARDEN=>out.intents=dock_turn(g.enemy,s,y),
        124=>y[PH]=m+1,
        120..=123=>elite_turn(g.enemy,y,m),
        107..=113=>new_turn(g,t,m),
        104=>{if m==0{y[PW]=1}if m==2{y[BOOST]+=3}out.intents=7&!(1<<m)},
        _=>unreachable!()
    }
    if t.won(){out.draw=0;return out}
    t.x[WOUNDED]=t.x[WOUNDED].min(1);
    if t.x[MANTLE]>0{
        out.cost+=t.x[CONSEQUENCE];hurt_now(&mut t.x);
        t.x[D]+=t.x[MANTLE];
        burn(t);collapse(g,t);
        if t.won(){out.draw=0;return out}
    }
    if t.x[BURN]!=0{
        hurt_now(&mut t.x);
        out.cost+=pay(&mut t.x,s.x[BURN]);
        burn(t);collapse(g,t);
        if t.won(){out.draw=0}
    }
    out
}
// Action 0 ends the turn. 1+4*k+j selects a type (k), then a target (j).
// 65..80 select from discard, 81 closes an optional selection, 82 uses the ampoule.
fn legal(g:&Game,s:State,buf:&mut [u8;96])->usize{
    let mut n=0;
    if s.x[REFLECTED]>0{buf[0]=0;return 1}
    if s.x[STAMPEDE]==2{buf[0]=0;return 1}
    if s.x[CHOICE]==UPGRADE_CHOICE{
        for j in 0..g.n{if count(s.h,j)>0&&upgrade_target(g,j).is_some(){buf[n]=65+j as u8;n+=1}}
        assert!(n>0);return n
    }
    if s.x[CHOICE]==SELECT_GHOST{
        for j in 0..g.n{if count(s.h,j)>0&&!ghosted(g.cards[j],s,j){buf[n]=65+j as u8;n+=1}}
        return n
    }
    if s.x[CHOICE]!=0{
        let items=if matches!(s.x[CHOICE],ASH_CHOICE|THROW|CHOOSE_FUEL){s.h}else if matches!(s.x[CHOICE],CLEANSE|FORESEE){s.b}else{s.r};
        for j in 0..g.n{if count(items,j)!=0{buf[n]=65+j as u8;n+=1}}
        if !matches!(s.x[CHOICE],9|MEMORY_CHOICE|CLEANSE|THROW|FORESEE|CHOOSE_FUEL){buf[n]=81;n+=1}
        return n
    }
    for k in 0..g.n{
        let c=printed(g,s,k);
        if unplayable(c)||locked(g,s,c){continue}
        let free=s.x[CHEAP]==k as u8+1;
        if free{
            if c.target!=1{buf[n]=88;n+=1}
            else{for j in 0..4{if s.x[loc(HP,j)]>0{buf[n]=if j==3{93}else{88+j as u8};n+=1}}}
        }
        if count(s.h,k)<=u8::from(free)||price(c,s,k)>s.x[E]{continue}
        let a=1+4*k as u8;
        if c.target!=1{buf[n]=a;n+=1}
        else{for j in 0..4{if s.x[loc(HP,j)]>0{buf[n]=a+j as u8;n+=1}}}
    }
    n=drink_menu(s,buf,n);
    buf[n]=0;n+1
}
fn play(g:&Game,s:State,act:u8)->Move{
    if s.x[REFLECTED]>0{
        assert_eq!(act,0);
        let mut z=Move::new(s);z.cost=s.x[REFLECTED];z.state.x[REFLECTED]=0;
        return z
    }
    if s.x[DEFER]>0{
        assert_eq!(act,0);assert_eq!(s.x[STAMPEDE],2);
        let mut z=s;z.x[DEFER]=0;
        let mut o=if z.won(){Move::new(z)}else{end_turn(g,z)};
        o.cost+=s.x[DEFER];return o
    }
    if (1..=64).contains(&act){
        let k=((act-1)/4)as usize;
        if s.x[DUPLICATE]>0||g.cards[k].kind==SPIRAL||s.x[TWICE]>0&&g.cards[k].hit!=0{return repeat_card(g,s,act,k)}
    }
    let mut o=play_inner(g,s,act);
    if (g.enemy==115&&o.state.x[2]==0)||(g.enemy==116&&o.state.x[1]==0){o.state.x[GRIP]=0}
    if g.enemy==113{
        if o.state.x[FORK]==SURPRISE{
            o.state.x[NEST]=o.draw;
            o.draw=1;
        }
        // Heist creates reward gold. The in-combat wallet stays debited.
    }
    if o.state.x[FORK]==BROOD{o.state.x[NEST]=o.draw;o.draw=1}
    if !o.turn&&o.cost>0{hurt_now(&mut o.state.x)}
    if g.enemy==FOG{collapse(g,&mut o.state)}
    o
}
fn play_inner(g:&Game,s:State,act:u8)->Move{
    if act==0{
        if auto_check(g,s){
            let mut m=Move::new(s);
            m.draw=1;m.state.x[STAMPEDE]=2;m.state.x[FORK]=POST_PLAY;return m
        }
        return end_turn(g,s)
    }
    let mut o=Move::new(s);
    let z=&mut o.state;
    if (82..88).contains(&act)||act==91||act==92{consume(&mut o,act);collapse(g,&mut o.state);return o}
    if (65..82).contains(&act){
        if act==81{z.x[CHOICE]=0;fan(z);return o}
        let k=act as usize-65;
        if z.x[CHOICE]==UPGRADE_CHOICE{forge_one(g,z,k);return o}
        if z.x[CHOICE]==CHOOSE_FUEL{consume_fuel(g,&mut o,k);return o}
        if z.x[CHOICE]==THROW{
            z.x[D]+=z.x[RAGE];fan(z);
            take(&mut z.h,k);add(&mut z.r,k);
            add(&mut z.r,z.x[WAIT]as usize-1);
            z.x[CHOICE]=0;z.x[WAIT]=0;return o
        }
        if z.x[CHOICE]==ASH_CHOICE{
            take(&mut z.h,k);z.x[USED]=1;
            if z.h==0{z.x[CHOICE]=0}
            return o
        }
        if z.x[CHOICE]==SELECT_GHOST{mark_ethereal(g,z,k);return o}
        if z.x[CHOICE]==FORESEE{extract(z,k);return o}
        if z.x[CHOICE]==CLEANSE{clean_card(z,k);return o}
        if z.x[CHOICE]==MEMORY_CHOICE{memory(z,k);return o}
        take(&mut z.r,k);
        if z.x[CHOICE]==9{
            add(&mut z.b,k);push_top(z,k);z.x[CHOICE]=0;z.x[D]+=z.x[RAGE];
            add(&mut z.r,z.x[WAIT]as usize-1);z.x[WAIT]=0;
        }else{
            add(&mut z.h,k);z.x[CHOICE]-=1;if z.r==0||size(z.h)==10{z.x[CHOICE]=0}
        }
        if z.x[CHOICE]==0{fan(z)}
        return o
    }
    let cheap=act>=88;
    let (k,j)=if cheap{(s.x[CHEAP]as usize-1,if act==93{3}else{(act-88)as usize})}else{((act as usize-1)/4,(act as usize-1)%4)};
    let c=printed(g,s,k);let id=if c.kind==SALE{0}else{c.kind};
    take(&mut z.h,k);
    if cheap{z.x[CHEAP]=0}else{z.x[E]-=price(c,s,k)}
    expire_grant(z,k);
    let original=after_use(g,z,k);
    let k=hone(g,z,original);
    if c.hit>0{z.x[NEXT_FREE]=z.x[NEXT_FREE].saturating_sub(1)}
    if z.h==0||!(matches!(id,BURNING_PACT|BRAND)||(id==TRUE_GRIT&&c.up!=0)){watch_card(z,c)}
    let after_thorns=g.enemy==105&&c.hit!=0&&id!=44;
    if after_thorns{z.x[D]-=z.x[RAGE]}
    if z.x[FROST]>0&&matches!(id,8|37|49|SHAWL){z.x[FROST]=0;z.x[D]+=7}
    if z.x[RIPPLE]==1&&c.hit!=0{z.x[RIPPLE]=2}
    if g.enemy==120{z.x[SLOW]+=1}
    if g.enemy==114&&skill(c)&&z.x[30]>0{
        z.x[30]+=1;
        if z.x[30]==11{z.x[D]+=7;z.x[30]=1}
    }
    if g.enemy==111&&s.x[PH]!=0&&skill(c){z.x[GATE]=1}
    let shield=if id==SECOND_WIND{0}else if c.block>0{c.block+s.x[DEX]+if matches!(id,1|35){s.x[FAST]}else{0}}else{0};
    let frail=(g.enemy==18&&s.x[PH]==2)||s.x[FRAIL]!=0;
    let shield=if frail&&shield>0&&z.x[BRACE]!=0{
        z.x[BRACE]=0;(shield as u16*6/4)as u8
    }else if frail{shield*3/4}else{shield};
    let times=if id==15&&s.x[USED]>0{2}else{1};
    if z.x[HOLD_BLOCK]!=0||z.x[ATTEMPT]!=0||z.x[BLOCK_HIT]!=0{
        card_gain(z,shield,times);
        if z.won(){return o}
    }else{
        let block=times*shield;
        if block>0&&z.x[BRACE]>0{z.x[D]+=block;z.x[BRACE]=0}
        z.x[D]+=block;
    }
    if id==30{o.cost+=1}
    if matches!(id,31|WALL){o.cost+=2}
    if id==BRAND{o.cost+=1}
    if id==OFFER{o.cost+=6}
    if o.cost>0{
        o.cost=pay(&mut z.x,o.cost);
        if defeated(&z.x){return o}
        if z.x[PUZZLE]>0{
            z.x[PUZZLE]=0;
            if z.x[NO_DRAW]==0{o.draw+=3}
        }
        burn(z);
        // Pay deferred Rupture only after the source resolves. Its own hits read s.
        if id!=BRAND||z.h==0{z.x[STR]+=s.x[BLOOD]}
    }
    if id==HAVOC||id==SWORD{
        if g.razor&&id==SWORD{z.x[PRE_SWORD]=1+c.up}
        z.x[FORK]=id;o.draw=1;o.after=k;fan(z);return o
    }
    let hits=if id==FIEND{size(z.h)}else if id==THRASH{2}else if id==TEAR{s.x[INJURIES]}else if id==PACT&&s.x[ASH]<4{0}else if id==FLAME{4+c.up}else if id==WIND{s.x[E]}else if id==50&&z.x[WOUNDED]==2{2+c.up}else if id==39{3+c.up}else if id==FIGHT||id==12||(id==11&&s.x[loc(VUL,j)]>0){2}else{1};
    let hits=if s.x[STEW]>0&&has_strike(s,k){assert!(matches!(id,0|12|13));2*hits}else{hits};
    if id==FIEND{z.h=0}
    if c.hit>0{
        let mut raw=(if id==SLAM{s.x[D]}else if id==MIND{size(s.b)}else{c.hit})as u16+s.x[STR]as u16+s.x[VIGOR]as u16;
        z.x[VIGOR]=0;
        if s.x[DUMMY]>0&&has_strike(s,k){raw+=3}
        if s.x[CANNON]>0&&c.up>0{raw+=3}
        if id==13{raw+=(2+c.up as u16)*g.strikes as u16}
        if id==48{raw+=(3+c.up as u16)*(s.x[ASH]-1)as u16}
        if id==38{raw+=(2+c.up as u16)*s.x[loc(VUL,j)]as u16}
        if id==17{raw+=s.x[RAMP]as u16}
        let mul=if (g.enemy==103&&s.x[PH]!=0)||(g.enemy==110&&s.x[SLIME]!=0){70}else if s.x[PW]!=0{75}else{100};
        for target in 0..4{
            if z.x[loc(HP,target)]==0||target!=j&&c.target!=2{continue}
            let vul=if s.x[loc(VUL,target)]!=0{3}else{2};
            let hit=if vul==3&&(s.x[PAPER_PHROG]>0||s.x[CRUEL]>0){
                (raw as u32*mul as u32*(6+s.x[PAPER_PHROG]+s.x[CRUEL])as u32/400).min(255)as u8
            }else if g.enemy==120{
                let boost=10+s.x[SLOW]as u32;
                (raw as u32*mul as u32*vul as u32*boost/2000).min(255)as u8
            }else if id==THRASH{
                ((raw as u32*100+fold_units(s)as u32)*mul as u32*vul as u32/20000).min(255)as u8
            }else{(raw as u32*mul as u32*vul as u32/200).min(255)as u8};
            for done in 0..hits{
                if z.x[loc(HP,target)]==0{break}
                z.hit(target,hit);
                if g.enemy==PHROG && s.x[PH]<2 && z.x[0]==0{
                    if id==WIND{z.x[29]=(hits-done-1)*u8::try_from(raw).unwrap()}
                    if id==23{z.x[30]=1}
                }
                if g.enemy==105&&spines(s.x[PH],target){
                    if z.x[D]<2{impact(z)}
                    o.cost+=2u8.saturating_sub(z.x[D]);z.x[D]=z.x[D].saturating_sub(2);
                }
            }
            if id==FISTS{z.x[D]+=hit}
            if z.x[loc(HP,target)]>0{
                if id==MANGLE{
                    if z.x[GATE]>0&&matches!(g.enemy,0|18){z.x[GATE]-=1}else{z.x[DRAIN+target]+=10+5*c.up}
                }
                if id==45{
                    if z.x[GATE]>0&&matches!(g.enemy,0|18){z.x[GATE]-=1}else{z.x[loc(WEAK,target)]+=1+c.up}
                }
                if id==24{
                    if z.x[GATE]>0&&matches!(g.enemy,0|18){z.x[GATE]-=1}else{z.x[loc(WEAK,target)]+=1+c.up}
                }
                let v=match id{2=>2+c.up,23=>1,24=>1+c.up,29=>s.x[loc(VUL,target)],_=>0};
                if v>0{
                    if z.x[GATE]>0&&matches!(g.enemy,0|18){z.x[GATE]-=1}else{z.x[loc(VUL,target)]+=v;o.draw+=s.x[VICIOUS]}
                }
            }
        }
    }
    if g.enemy==GARDEN && c.hit>0{skittish(s,z)}
    if after_thorns{z.x[D]+=z.x[RAGE]}
    if g.enemy==PHROG&&s.x[PH]<2&&s.x[0]>0&&z.x[0]==0{z.x[FORK]=BROOD}
    if g.enemy==113&&s.x[0]>0&&z.x[0]==0{z.x[FORK]=SURPRISE}
    collapse(g,z);
    if g.enemy==107&&!z.won(){
        for j in 0..3{if s.x[j]>0&&z.x[j]==0{z.x[STUN]=1;z.x[BOOST]+=5}}
    }
    if z.won(){return o}
    if s.x[HORN]>0&&c.hit>0&&s.x[loc(HP,j)]>0&&z.x[loc(HP,j)]==0{
        assert_eq!(c.target,1);
        assert_eq!(s.x[NO_DRAW],0);
        z.x[E]+=1;fan(z);z.x[FORK]=ON_KILL;o.after=k;o.draw=1;return o
    }
    let mut exhaust=false;
    match id{
        0|1|2|4|5|11|12|13|15|23|24|27|30|31|35|38|39|50=>(),
        SLAM|FLAME|HOWL|MANGLE|PACT|TEAR=>(),
        FIEND=>exhaust=true,
        THRASH|PILLAGE=>{
            z.x[FORK]=if id==THRASH{THRASH_FORK}else{PILLAGE_FORK};
            o.after=k;o.draw=1;fan(z);return o
        }
        FEEL_NO_PAIN=>{z.x[PAIN]+=3+c.up;return o},
        WALL|ROCK=>(),
        COLOSSUS=>z.x[GIANT]+=1,
        ONE_TWO=>z.x[TWICE]+=1+c.up,
        PRIMAL=>boulders(g,z),
        CASCADE=>{
            let n=s.x[E]+c.up;
            if n>0{
                assert!(n<=4);
                z.x[ORDER_N]=n;z.x[FORK]=CASCADE;o.draw=1;o.after=k;return o
            }
        },
        ARMAMENTS=>forge(g,z,k,c.up>0),
        DRUM=>o.draw=2,
        STONE_ARMOR=>{z.x[PLATE]+=4+2*c.up;return o},
        DEMON_FORM=>{z.x[FORM]+=3+c.up;return o},
        PYRE=>{z.x[BONUS_ENERGY]+=1+c.up;return o},
        CRUELTY=>{z.x[CRUEL]+=1+c.up;return o},
        RUPTURE=>{z.x[BLOOD]+=1+c.up;return o},
        ENTRY=>exhaust=true,
        FINESSE|FLASH=>o.draw=1,
        IMPATIENT=>if !(0..g.n).any(|j|count(z.h,j)>0&&g.cards[j].hit>0){o.draw=2+c.up},
        MASTER=>{exhaust=true;o.draw=3+c.up},
        MIND|LAST_GUARD|LAST_STRIKE|FISTS=>(),
        PRODUCE=>{exhaust=true;z.x[E]+=2+c.up},
        PROLONG=>{z.x[BANK]+=z.x[D];exhaust=c.up==0},
        PROWESS=>{z.x[STR]+=1+c.up;z.x[DEX]+=1+c.up;return o},
        SCRAWL=>{exhaust=true;o.draw=10-size(z.h)},
        SHOCK=>{exhaust=true;shockwave(g,z,3+2*c.up)},
        ETERNAL=>{z.x[PLATE]+=9+3*c.up;return o},
        PERSIST=>{z.x[HOLD_BLOCK]=1;return o},
        DOUBLE_GUARD=>{z.x[DOUBLE_FIRST]=1;return o},
        RETALIATE=>{z.x[BLOCK_HIT]+=6+2*c.up;return o},
        FASTEN=>{z.x[FAST]+=4+2*c.up;return o},
        OFFER=>{o.draw=3+2*c.up;z.x[E]+=2;exhaust=true},
        DOMINATE=>{
            if matches!(g.enemy,0|18)&&z.x[GATE]>0{z.x[GATE]-=1}
            else{z.x[loc(VUL,j)]+=1+c.up}
            z.x[STR]+=z.x[loc(VUL,j)];exhaust=true
        },
        RITUAL_CARD=>{if z.x[USED]!=0{z.x[E]+=3+c.up}exhaust=true},
        SECOND_WIND=>sweep(g,z,c),
        FLAME_BARRIER=>z.x[HEAT]+=4+2*c.up,
        TRUE_GRIT if c.up==0&&z.h!=0=>{
            z.x[FORK]=TRUE_GRIT;o.after=k;o.draw=1;return o
        },
        BURNING_PACT|BRAND|TRUE_GRIT=>if z.h!=0{
            z.x[CHOICE]=CHOOSE_FUEL;z.x[WAIT]=k as u8+1;
            if size(z.h)==1{let j=z.h.trailing_zeros()as usize/8;consume_fuel(g,&mut o,j);return o}
        }else if id==BURNING_PACT{o.draw=2+c.up}else if id==BRAND{z.x[STR]+=1+c.up},
        HUNGER=>{z.x[VICIOUS]+=1+c.up;return o},
        WIND|SPIRAL|CLASH|EPIC|DAGGER|GHOST_STRIKE|GHOST_DEFEND=>(),
        GHOST_ANGER=>add(&mut z.r,k),
        SCULPT=>sculpt(g,z,k),
        FIGHT=>{z.x[STR]+=3+c.up;if z.x[loc(HP,j)]>0{z.x[FOE_STR+j]+=1}},
        PLAN_CARD=>discount_hand(g,z),
        SHAWL=>{z.x[MANTLE]+=7+3*c.up;z.x[CONSEQUENCE]+=1;return o},
        44=>{
            z.x[WAIT]=k as u8+1;z.x[CHOICE]=THROW;
            if z.x[NO_DRAW]!=0{after_throw(z)}else{o.draw=1}
            return o
        },
        45=>dark(z),
        41=>{exhaust=true;if matches!(g.enemy,0|18)&&z.x[GATE]>0{z.x[GATE]-=1}else{z.x[loc(VUL,j)]+=3+c.up}},
        CINDER=>if z.h!=0{z.x[FORK]=id;o.draw=1;o.after=k;fan(z);return o},
        26=>{z.x[STR]+=3+c.up;z.x[SETUP]+=3+c.up},
        28=>z.x[RAGE]+=3+2*c.up,
        29=>exhaust=true,
        32=>if matches!(g.enemy,0|18)&&z.x[GATE]>0{z.x[GATE]-=1}else{z.x[loc(VUL,j)]+=1+c.up},
        34=>summon(z,k,c),
        6=>o.draw=1+c.up,
        7=>o.draw=1,
        25=>{o.draw=1;exhaust=true},
        8=>{z.x[STR]+=2+c.up;return o},
        9=>exhaust=true,
        10=>{o.cost=3;z.x[E]+=2+c.up;burn(z);z.x[STR]+=z.x[BLOOD]}
        37=>{z.x[INFERNO]+=6+3*c.up;z.x[BURN]+=1;return o},
        14=>add(&mut z.r,original),
        16|46=>z.x[KEEP]+=1,
        47=>z.x[NEXT_FREE]+=1,
        48=>(),
        49=>{z.x[STAMPEDE]=1;return o},
        17=>z.x[RAMP]+=5+5*c.up,
        18=>{if z.x[NO_DRAW]==0{o.draw=3+c.up}z.x[NO_DRAW]+=1},
        19=>if z.r!=0{
            if size(z.r)==1{
                let k=z.r.trailing_zeros()/8;
                z.b+=z.r;z.r=0;push_top(z,k as usize);
            }else{z.x[CHOICE]=9;z.x[WAIT]=k as u8+1;z.x[D]-=z.x[RAGE]}
        },
        20=>{exhaust=true;if z.r!=0{z.x[CHOICE]=2+c.up}},
        _=>unreachable!()
    }
    if z.x[CHOICE]==0{fan(z)}
    if id!=18&&z.x[NO_DRAW]!=0{o.draw=0}
    if exhaust{
        z.x[USED]=1;
        z.x[D]+=z.x[PAIN];
        let bonus=exhaust_draw(z);
        if z.x[NO_DRAW]==0{o.draw+=bonus}
    }
    else if o.draw>0||z.x[CHOICE]!=0{o.after=k}
    else{add(&mut z.r,k)}
    o
}
