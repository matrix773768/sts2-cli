pub const TRICK:u8=254;
pub const BOLAS:u8=255;
#[test]
fn shot_and_return(){
    let mut g=Game{n:3,enemy:121,..Game::default()};
    g.cards[0]=Card{kind:TRICK,energy:1,hit:12,block:0,target:1,up:0};
    g.cards[1]=Card{kind:BOLAS,energy:0,hit:3,block:0,target:1,up:0};
    g.cards[2]=Card{kind:0,energy:1,hit:6,block:0,target:1,up:0};
    let mut s=State::default();s.h=one(0)+one(1)+one(2)*2;
    s.x[0]=125;s.x[E]=5;
    let t=play(&g,s,1).state;
    assert_eq!((t.h,t.r,t.x[0],t.x[ARROW_TTL],t.x[LODGED]),(s.h,0,113,3,1));
    let u=play(&g,t,1).state;
    assert_eq!((u.h,u.r,u.x[0],u.x[ARROW_TTL]),(s.h-1,1,113,3));
    let mut u=play(&g,t,5).state;
    assert_eq!((u.x[0],u.x[RETURNING],u.x[ARROW_TTL]),(110,2,2));
    for _ in 0..2{u=play(&g,u,9).state}
    assert_eq!(u.x[LODGED],0);
    let mut z=play(&g,u,1).state;
    assert_eq!((z.x[0],z.x[ARROW_TTL],z.h),(86,3,1));
    return_hatchet(&mut z);
    assert_eq!((z.h,z.r,z.x[RETURNING]),(one(0)+one(1),2*one(2),0));
}
