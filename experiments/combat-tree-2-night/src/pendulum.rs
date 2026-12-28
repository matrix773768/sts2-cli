#[test]
fn wide_high_power_and_attack_sale(){
    let mut g=Game::default();g.enemy=SOUL;g.n=18;
    g.cards[0]=Card{kind:0,up:0,hit:6,energy:1,target:1,block:0};
    g.cards[10]=Card{kind:51,up:1,hit:0,energy:3,target:0,block:20};
    g.cards[14]=Card{energy:0,kind:52,..g.cards[0]};
    g.cards[15].kind=BECKON;
    g.cards[16].kind=3;
    g.cards[17]=Card{kind:8,up:0,hit:0,energy:1,target:0,block:0};
    let mut s=State::default();s.x[HP]=215;s.x[E]=3;s.h=2*one(0)+one(10)+one(16)+one(17);
    let m=play(&g,s,41);assert_eq!(m.state.h,2*one(14)+one(16)+one(17));
    assert_eq!(m.state.x[E],0);
    let mut t=m.state;t.x[E]=1;
    let mut a=[0;96];let n=legal(&g,t,&mut a);
    assert!(a[..n].contains(&57) && a[..n].contains(&133));
    let q=play(&g,t,133);
    assert_eq!((q.state.h,q.state.x[E]),(2*one(14)+one(16),0));
    let p=play(&g,q.state,57);
    assert_eq!(p.state.x[HP],207);
    assert_eq!(count(p.state.r,0),1);
}
