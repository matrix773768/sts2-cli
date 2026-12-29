//! Optional post-b6 Act II experiment. No combat driver, network or strategy.
//! PH is the single-enemy phase or pair parity. The four private motion lanes
//! only apply to Exoskeletons. The ROOM tags are disjoint from the Act I uses.
use crate::*;
pub(crate) const TUNNEL:u8=207;
pub(crate) const CLAMPS:u8=208;
pub(crate) const EXO:u8=209;
pub(crate) const MOTION2:usize=378;
pub(crate) const HIVE_ROLL:u8=243;
// First observed turn is already initialized. One extra energy on turns 3+.
pub(crate) fn hive_energy(x:&mut [u8;KEYS]){
    match x[382]{1=>x[382]=2,2=>x[E]+=1,_=>()}
}
pub(crate) fn hive_attack(i:u8,s:State,j:usize)->(u8,u8){
    match i{
        TUNNEL=>[(15,1),(0,0),(28,1),(0,0)][s.x[PH]as usize],
        CLAMPS=>if s.x[PH]as usize==j{(9,2)}else{(0,0)},
        // A priced end-turn fragment precedes the reveal. No concrete
        // attack may be exposed to the evaluator in the pending lane.
        EXO=>[(1,4),(9,1),(0,0),(0,0)][s.x[MOTION2+j]as usize],
        _=>unreachable!()
    }
}
pub(crate) fn hive_step(g:&Game,t:&mut State,start:u8,m:u8){
    match g.enemy{
        TUNNEL=>t.x[PH]=match m{
            0=>1,
            1=>{t.x[SHIELD]=37;2}
            2=>2,
            // Breaking the block on its own action schedules a full stun.
            3=>if start==2{3}else{0},
            _=>unreachable!()
        },
        CLAMPS=>{
            if t.x[1-m as usize]!=0{
                let k=(0..g.n).find(|&j|g.cards[j].kind==33).unwrap();
                for _ in 0..3{add(&mut t.r,k)}
            }
            t.x[PH]=1-m
        },
        EXO=>{
            t.x[PH]=0;
            for j in 0..4{
                if t.x[loc(HP,j)]==0{t.x[MOTION2+j]=0;continue}
                t.x[MOTION2+j]=match t.x[MOTION2+j]{
                    0=>1, // Skitter cannot repeat.
                    1=>2, // Mandible always goes to Enrage.
                    2=>{t.x[strength_lane(j)]+=2;3} // 3 = pending fair choice.
                    _=>unreachable!()
                }
            }
        },
        _=>unreachable!()
    }
}
pub(crate) fn hive_queue(s:&mut State){
    let mut random=false;
    for j in 0..4{
        if s.x[loc(HP,j)]==0{s.x[MOTION2+j]=0}
        random|=s.x[MOTION2+j]==3;
    }
    if random{assert_eq!(s.x[FORK],0);s.x[FORK]=HIVE_ROLL;}
}
pub(crate) fn hive_product(g:&Game,mut m:Move,audit:bool)->(u64,Mass){
    m.state.x[FORK]=0;
    let (mut d,mut rows)=branches(g,m,audit);
    for k in 0..4{
        let j=if audit{3-k}else{k};
        if m.state.x[MOTION2+j]!=3{continue}
        assert_ne!(m.state.x[loc(HP,j)],0);
        d=d.checked_mul(2).unwrap();
        for idx in 0..rows.len(){
            let(mut b,w)=rows[idx];
            rows[idx].0.x[MOTION2+j]=0;
            b.x[MOTION2+j]=1;
            rows.push((b,w));
        }
    }
    (d,rows)
}
#[cfg(test)]
mod tests{
    use super::*;
    #[test]
    fn public_energy_schedule(){
        let mut s=State::default();s.x[382]=1;
        for n in [3,4,4,4]{s.x[E]=3;hive_energy(&mut s.x);assert_eq!(s.x[E],n);}
        s.x[382]=0;s.x[E]=3;hive_energy(&mut s.x);assert_eq!(s.x[E],3);
    }
    #[test]
    fn horn_draw_is_not_part_of_pillage(){
        let mut g=Game::default();g.enemy=PHROG;g.n=3;
        g.cards[0]=Card{kind:PILLAGE,hit:6,energy:1,target:1,block:0,up:0};
        g.cards[1].kind=1;g.cards[2].kind=0;g.cards[2].hit=6;
        let mut s=State::default();s.x[PH]=2;s.x[0]=4;s.x[1]=13;
        s.x[E]=1;s.x[HORN]=1;s.h=one(0);s.b=2*one(1)+one(2);
        let m=play(&g,s,1);
        assert_eq!((m.state.x[E],m.state.x[FORK]),(1,ON_KILL));
        for audit in [false,true]{
            let (d,v)=branches(&g,m,audit);
            let mut mass=0;
            for (t,w) in v{
                assert_eq!(t.r,one(0));assert!(size(t.h)>=2);
                if size(t.h)==3{mass+=w}
            }
            assert_eq!(3*mass,d);
        }
    }
    #[test]
    fn tunnel_keeps_partial_armor_and_consumes_one_stun(){
        let g=Game{enemy:TUNNEL,..Default::default()};
        let mut s=State::default();s.x[ROOM]=TUNNEL;s.x[0]=92;
        let a=end_turn(&g,s);assert_eq!((a.cost,a.state.x[PH]),(15,1));
        let mut b=end_turn(&g,a.state).state;
        assert_eq!((b.x[PH],b.x[SHIELD]),(2,37));
        b.hit(0,25);let v=end_turn(&g,b);
        assert_eq!((v.cost,v.state.x[SHIELD],v.state.x[0]),(28,12,92));
        let mut y=v.state;y.hit(0,12);
        assert_eq!((y.x[PH],y.x[SHIELD],y.x[0]),(3,0,92));
        let z=end_turn(&g,y);assert_eq!((z.cost,z.state.x[PH]),(0,0));
        let mut w=v.state;w.x[THORNS]=15;
        let q=end_turn(&g,w);
        assert_eq!((q.cost,q.state.x[PH],q.state.x[0]),(28,3,89));
        assert_eq!(end_turn(&g,q.state).cost,0);
    }
    #[test]
    fn clamp_pair_alternates_only_live_sources(){
        let mut g=Game::default();g.enemy=CLAMPS;g.n=1;g.cards[0].kind=33;
        let mut s=State::default();s.x[ROOM]=CLAMPS;s.x[..2].fill(42);
        let m=end_turn(&g,s);
        assert_eq!((m.cost,m.state.x[PH],size(m.state.r)),(18,1,3));
        let mut y=m.state;y.hit(0,42);
        let turn=end_turn(&g,y);assert_eq!((turn.cost,turn.state.x[PH],size(turn.state.r)),(18,0,3));
        assert_eq!(end_turn(&g,turn.state).cost,0);
    }
    #[test]
    fn exoskeleton_product_law(){
        let mut g=Game::default();g.enemy=EXO;g.n=2;g.cards[0].kind=1;
        let mut s=State::default();s.x[ROOM]=EXO;s.x[..3].fill(27);s.x[57]=27;
        s.x[MOTION2..MOTION2+4].copy_from_slice(&[0,1,2,2]);
        s.b=3*one(0)+3*one(1);s.hit(0,23);
        assert_eq!(s.x[0],18);
        let m=end_turn(&g,s);
        assert_eq!((m.cost,m.state.x[FORK]),(13,HIVE_ROLL));
        let (a,u)=branches(&g,m,false);let (b,v)=branches(&g,m,true);
        let marginal=|rows:Mass|{
            let mut p=[0u64;8];
            for (x,n) in rows{
                assert_eq!(x.x[FORK],0);
                assert_eq!(&x.x[MOTION2..MOTION2+2],&[1,2]);
                assert_eq!(x.x[strength_lane(3)],2);
                let key=(x.x[MOTION2+2]*2+x.x[MOTION2+3])as usize;
                p[key*2+usize::from(count(x.h,1)==3)]+=n
            }
            p
        };
        assert_eq!(marginal(u),[a/8;8]);assert_eq!(marginal(v),[b/8;8]);
    }
}
