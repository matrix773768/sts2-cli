// Single additional generated attack. All counters affecting later
// observations are public or reconstructed from observed damage events.
const SLAM:u8=67;
const FLAME:u8=68;
const FIEND:u8=69;
const HOWL:u8=70;
const MANGLE:u8=71;
const PACT:u8=72;
const PILLAGE:u8=73;
const TEAR:u8=74;
const THRASH:u8=75;
const PILLAGE_FORK:u8=76;
const THRASH_FORK:u8=77;
const DRAIN:usize=128;
const INJURIES:usize=132;
const FOLD:usize=133;
const REFLECTED:usize=135;
fn impact(s:&mut State){
    if s.x[INJURIES]>0{s.x[INJURIES]+=1}
}
fn injury_count(s:State,i:u8,next:&mut State){
    if s.x[INJURIES]==0{return}
    let mut guard=s.x[D];
    for j in 0..4{
        let (hit,n)=intent_damage(i,s,j);
        for _ in 0..n{if hit>guard{impact(next)}guard=guard.saturating_sub(hit)}
    }
}
fn fold_units(s:State)->u16{u16::from_le_bytes([s.x[FOLD],s.x[FOLD+1]])}
fn random_fold(g:&Game,s:State,k:usize,verify:bool)->(u64,Mass){
    let mut found=vec![];let mut n=0;
    for (j,w) in items(s.h,verify){
        let c=printed(g,s,j);
        if c.hit==0{continue}
        let mut y=s;take(&mut y.h,j);add(&mut y.r,k);
        y.x[USED]=1;
        let mut base=c.hit as u16;
        if c.kind==13{base+=(2+c.up as u16)*g.strikes as u16}
        if c.kind==SLAM{base=s.x[D]as u16}
        let pct=if g.enemy==103&&s.x[PH]>0{70}else if s.x[PW]!=0{75}else{100};
        let delta=(base+s.x[STR]as u16)*pct;
        let units=fold_units(s)+delta;
        y.x[FOLD..FOLD+2].copy_from_slice(&units.to_le_bytes());
        n+=w;merge(&mut found,y,w)
    }
    if n==0{let mut y=s;add(&mut y.r,k);return (1,vec![(y,1)])}
    (n,found)
}
fn chain_draw(g:&Game,mut s:State,k:usize,verify:bool)->(u64,Mass){
    if size(s.h)>=10||s.x[NO_DRAW]!=0||s.b==0&&s.r==0{
        add(&mut s.r,k);return (1,vec![(s,1)])
    }
    if s.b==0{s.b=s.r;s.r=0}
    let mut parts=vec![];
    let known=s.x[TOP];
    let source=if known>0{one(known as usize-1)}else{s.b};
    let mut draws=items(source,verify);
    if verify{draws.reverse()}
    for (j,w) in draws{
        let mut y=s;
        if known>0{pop_top(&mut y)}
        take(&mut y.b,j);add(&mut y.h,j);
        let (d,v)=if g.cards[j].hit!=0{chain_draw(g,y,k,verify)}else{
            add(&mut y.r,k);(1,vec![(y,1)])
        };
        parts.push((w,d,v))
    }
    conditional(parts)
}
