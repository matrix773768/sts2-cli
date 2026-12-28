pub(crate) fn new_host(t:&mut State){
    // The normal death hook already clears HP, block, weakness,
    // vulnerability, poison, doom and demise. Only the occupied slot
    // must be reset. Incoming Lariat waves are kept separately.
    for i in [FOE_STR,DRAIN,SHRINK8]{t.x[i]=0;}
    t.x[SHACKLED]&=!1;
}
#[test]
fn new_worm_is_not_the_host(){
    let mut s=State::default();
    s.x[FOE_STR]=3;s.x[DRAIN]=2;s.x[SHRINK8]=1;s.x[SHACKLED]=1;
    s.x[STR]=5;s.x[FORK]=BROOD;
    let g=Game{enemy:PHROG,..Game::default()};
    let (d,all)=spawn_mass(&g,Move::new(s),false);
    assert_eq!(d,120);assert_eq!(all.len(),120);
    for (z,n)in all{
        assert_eq!(n,1);assert_eq!(z.x[STR],5);
        for i in [FOE_STR,DRAIN,SHRINK8,SHACKLED]{assert_eq!(z.x[i],0);}
    }
}
#[test]
fn effigy_multi(){
    let mut s=State::default();s.x[0]=82;s.x[STR]=6;s.x[SLOW]=3;
    let c=Card{kind:43,up:0,energy:1,hit:3,block:0,target:3};
    for rev in [false,true]{
        let (d,ys)=toss(s,c,120,rev);assert_eq!(ys.len(),1);
        assert_eq!(ys[0].0.x[0],52);assert_eq!(ys[0].1,d);
        let (_,ys)=toss(s,c,121,rev);assert_eq!(ys[0].0.x[0],55);
    }
}
