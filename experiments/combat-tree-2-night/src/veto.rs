#[test]
fn stampede_veto_after_one_play(){
    let mut g=Game{enemy:BEAST,n:2,..Game::default()};
    g.cards[0]=Card{kind:0,up:0,energy:1,hit:6,block:0,target:1};
    g.cards[1]=Card{kind:2,up:0,energy:2,hit:8,block:0,target:1};
    let mut s=State::default();s.x[ROOM]=BEAST;s.x[RINGING]=2;
    s.x[PH]=4;s.x[0]=6;s.x[STR]=5;s.x[STAMPEDE]=2;
    s.h=one(0)+one(1);
    let (d,v)=post_play(&g,s,false);
    assert_eq!(v.len(),2);
    for (z,w)in v{
        assert_eq!(w*2,d);assert_eq!(z.x[0],6);
        assert_eq!(size(z.h),1);assert_eq!(size(z.r),1);
    }
    s.x[RINGING]=1;
    let (_,v)=post_play(&g,s,false);
    assert!(v.iter().all(|(t,_)|t.x[0]==0));
}
