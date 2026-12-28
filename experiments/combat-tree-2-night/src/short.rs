#[test]
fn wide_last_slot(){
    let mut g=Game::default();g.n=TYPES;g.cards[25].kind=36;
    let mut s=State::default();s.x[0]=100;s.b=2*one(24)+one(25);
    let mut m=Move::new(s);m.draw=2;
    let (d,x)=branches(&g,m,false);
    let (p,y)=branches(&g,m,true);
    assert_eq!((d,p),(3,3));
    assert!(x.len()==2 && x.iter().all(|q|y.contains(q)));
    assert!(x.iter().any(|(s,n)|*n==2&&count(s.h,25)==1));
    s.x[CHOICE]=CHOOSE_FUEL;s.h=s.b;s.b=0;
    let mut a=[0;96];let k=legal(&g,s,&mut a);
    assert_eq!(&a[..k],&[173,174]);
}
