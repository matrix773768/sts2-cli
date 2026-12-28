#[test]
fn child_attack_precedes_parent_slow_credit(){
    let mut g=Game{enemy:120,n:4,..Game::default()};
    g.cards[0]=Card{kind:40,up:1,energy:0,hit:0,block:0,target:0};
    g.cards[1]=Card{kind:20,up:0,energy:1,hit:10,block:0,target:1};
    g.cards[2]=Card{kind:1,up:0,energy:1,hit:0,block:5,target:0};
    g.cards[3]=Card{kind:0,up:0,energy:1,hit:6,block:0,target:1};
    let mut s=State::default();s.x[0]=132;s.b=one(1);s.r=2*one(2);s.x[SLOW]=3;
    for strict in [false,true]{
        let (d,v)=forced(&g,s,1,0,0,strict);
        assert_eq!(v.len(),1);
        let (u,w)=v[0];assert_eq!(w,d);
        assert_eq!((u.x[0],u.x[SLOW],u.x[CHOICE]),(120,4,2));
        let mut p=play(&g,u,81).state;
        assert_eq!((p.x[SLOW],p.x[CHOICE],p.r),(4,0,s.r+1));
        p.h=one(3);p.x[E]=1;
        let b=play(&g,p,13).state;
        assert_eq!((b.x[0],b.x[SLOW]),(112,5));
    }
}
