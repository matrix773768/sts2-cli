// In the small single-world table the Rampage growth vector is free.
// Store the public history of the earlier grants there (not in the bag).
fn fire_room(s:&State)->bool{matches!(s.x[ROOM],195|STOKE_ROOM)}
fn fire_lock(g:&Game,s:&State)->bool{
    if s.x[ROOM]!=195{return s.x[378]!=0}
    if s.x[378]==0{return false}
    let old=s.x[320..336].iter().chain(s.x[378..382].iter()).filter(|&&z|z!=0).count();
    // Reserve the worst case before revealing any new card. Howl's
    // immediate exhaust reaction needs its own event dispatcher.
    (s.x[383]>>4)as usize+old+usize::from(size(s.h).saturating_sub(1))>TYPES ||
        (0..g.n).any(|i|g.cards[i].kind==HOWL && count(s.h,i)>0)
}
#[test]
fn recast_until_slot_cap(){
    let mut g=Game::default();g.n=4;g.enemy=4;
    g.cards[0]=Card{kind:SHELVED,energy:1,hit:0,block:0,target:0,up:0};
    for k in 1..4{g.cards[k]=attack_at(k as u8).unwrap()}
    let mut s=State::default();s.x[ROOM]=195;s.x[18]=4;s.x[HP]=74;s.x[ASH]=1;
    for wave in 0..3{
        s.h=one(0)+one(1)*4;
        let y=generation_view(&g,&s).unwrap().unwrap_or_else(||g.clone());
        assert!(!fire_lock(&y,&s));
        let m=play(&y,s,1);
        assert_eq!(generation_mass(&m),Some(78u64.pow(4)));
        let code=(7+wave)*78u64.pow(3)+8*78*78+12*78+18;
        s=reveal_generation(&g,m,code).unwrap();
        assert_eq!(s,reveal_generation(&y,m,code).unwrap());
        assert_eq!(s.x[320..336].iter().filter(|&&t|t!=0).count()as u64,4*wave);
        let cur=stoke_view(&g,&s).unwrap();let again=stoke_view(&cur,&s).unwrap();
        assert_eq!(cur.cards,again.cards);
        assert_eq!(cur.strikes,again.strikes);
    }
    s.h=one(0)+one(1);assert!(fire_lock(&g,&s));
    assert_eq!(s.x[ASH],13);
}
