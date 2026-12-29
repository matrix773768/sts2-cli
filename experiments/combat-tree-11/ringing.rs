
#[test]
fn vetoed_feed_exhausts_without_fatal_reward() {
    let mut g=Game{enemy:BEAST,n:2,..Default::default()};
    g.cards[0]=Card{kind:FEED,up:0,energy:1,hit:10,block:0,target:1};
    g.cards[1]=Card{kind:12,up:0,energy:1,hit:5,block:0,target:1};
    let mut s=State::default();
    s.x[ROOM]=BEAST;s.x[RINGING]=2;s.x[STAMPEDE]=2;
    s.x[PH]=4;s.x[0]=6;s.x[ASH]=1;
    s.x[LIFE]=43;s.x[MAX_LIFE]=80;
    s.h=one(0)+one(1);
    let (d,v)=post_play(&g,s,false);
    assert_eq!(v.len(),2);
    for (z,w) in v {
        assert_eq!(w*2,d);
        assert_eq!((z.x[0],z.x[MAX_LIFE]),(6,80));
        if z.h==one(0){assert_eq!((z.r,z.x[ASH]),(one(1),1));}
        else{assert_eq!((z.r,z.x[ASH]),(0,2));}
    }
}
