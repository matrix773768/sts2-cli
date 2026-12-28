use crate::*;
pub(crate) const AFTER:u8=219;
pub(crate) const VISIT:u8=199;
pub(crate) const SPEAR:u8=215;
pub(crate) const FOCUSED:u8=216;
pub(crate) const FEEBLE:u8=217;
pub(crate) const BUTTON:u8=218;
pub(crate) const TEMP_FOCUS:usize=378;
pub(crate) const NO_CARD_GUARD:usize=379;
pub(crate) fn denies(x:&[u8;KEYS])->bool{x[ROOM]==VISIT && x[NO_CARD_GUARD]!=0}
pub(crate) fn retire(x:&mut [u8;KEYS]){
    x[TEMP_FOCUS]=0;
    x[NO_CARD_GUARD]=x[NO_CARD_GUARD].saturating_sub(1);
}
pub(crate) fn reduce_now(g:&Game,z:&mut State,j:usize,n:u8){
    if z.x[GATE]>0 && matches!(g.enemy,0|18){z.x[GATE]-=1}
    else{z.x[drain_lane(j)]+=n}
}
#[cfg(test)]
mod checks{
    use super::*;
    #[test]
    fn powered_block_only(){
        let mut s=State::default();
        s.x[ROOM]=VISIT;
        s.x[NO_CARD_GUARD]=2;s.x[TEMP_FOCUS]=2;
        grant_block(&mut s,8,true,1);grant_block(&mut s,6,false,1);
        assert_eq!(armor(&s.x),6);
        retire(&mut s.x);assert!(denies(&s.x));assert_eq!(s.x[TEMP_FOCUS],0);
        retire(&mut s.x);assert!(!denies(&s.x));
    }
    #[test]
    fn touch_artifact(){
        let mut s=State::default();
        let mut g=Game::default();g.enemy=18;s.x[GATE]=1;
        reduce_now(&g,&mut s,0,8);assert_eq!(s.x[GATE],0);assert_eq!(s.x[DRAIN],0);
        reduce_now(&g,&mut s,0,11);assert_eq!(s.x[DRAIN],11);
        assert!(ethereal(Card{kind:FEEBLE,..Default::default()}));
    }
}

#[cfg(test)]
mod limits{
    use super::*;
    #[test]
    fn pet_guard_and_self_payment(){
        let mut s=State::default();
        let mut g=Game::default();
        g.enemy=121;s.x[0]=90;
        s.x[LIFE]=4;s.x[MAX_LIFE]=80;
        s.x[PET]=10;s.x[D]=6;
        let mut o=Move::new(s);
        resolve_hits(&g,s,&mut o,0);
        assert_eq!((o.cost,o.state.x[PET],o.state.x[LIFE]),(3,0,1));
        let mut p=Move::new(s);
        p.state.x[BARRIER]=1;
        resolve_hits(&g,s,&mut p,0);
        assert_eq!((p.cost,p.state.x[PET],p.state.x[BARRIER]),(0,10,0));
        assert_eq!(self_cost(&mut p.state.x,1),1);
        assert_eq!(p.state.x[PET],10)
    }
    #[test]
    fn stars(){
        let mut g=Game::default();g.n=1;
        g.cards[0]=Card{kind:SPEAR,up:0,energy:1,hit:8,block:0,target:1};
        let mut s=State::default();s.h=1;s.x[E]=1;s.x[0]=16;
        assert!(locked(&g,s,g.cards[0]));
        s.x[STAR_HI]=1;
        assert!(!locked(&g,s,g.cards[0]));
        let t=play(&g,s,1).state;
        assert_eq!((t.x[STAR_HI],t.x[STAR_LO],t.x[0]),(0,255,6));
    }
    #[test]
    fn eels(){
        let mut s=State::default();s.x[0]=77;s.x[SHRIEK]=75;s.x[SHIELD]=1;
        let mut lethal=s;
        s.hit(0,2);assert_eq!(s.x[PH],0);
        s.hit(0,1);assert_eq!(s.x[PH],2);
        elite_turn(123,&mut s.x,2);elite_turn(123,&mut s.x,3);
        s.hit(0,1);assert_eq!((s.x[PH],s.x[PV],s.x[0]),(0,99,74));
        lethal.hit(0,78);assert!(lethal.won() && lethal.x[PH]!=2)
    }
    #[test]
    fn colony_side(){
        let mut s=State::default();s.x[0]=80;s.x[SHELL]=21;
        s.hit(0,18);s.hit(0,35);s.hit(0,20);assert_eq!(s.x[0],60);
        elite_turn(122,&mut s.x,2);s.hit(0,50);
        assert_eq!(s.x[0],40);
    }
    #[test]
    fn same_attack_crosses_host(){
        let mut s=State::default();s.x[0]=3;
        let c=Card{kind:SWORD,hit:3,target:3,..Default::default()};
        for hp in [3,7,10]{
            s.x[0]=hp;
            let (d,a)=toss(s,c,PHROG,false);
            let (e,b)=toss(s,c,PHROG,true);
            let dist=|v:Mass|{
                let mut table=std::collections::HashMap::new();
                for (y,n) in v{*table.entry(y).or_insert(0u64)+=n;}
                table
            };
            let t=dist(a);assert_eq!(d,e);assert_eq!(t,dist(b));
            assert_eq!(t.values().sum::<u64>(),d);
            if hp==10{assert_eq!(t.len(),1);assert_eq!(t.keys().next().unwrap().x[0],1);continue}
            for y in t.keys(){
                assert_eq!(y.x[PH],2);
                let sum=(0..4).map(|j|y.x[loc(HP,j)] as u32).sum::<u32>();
                assert!((78..=82).contains(&(sum+if hp==3{6}else{0})));
            }
        }
    }
}
