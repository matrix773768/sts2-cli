
#[test]
fn player_side_after_demise() {
    let mut s=State::default();
    s.x[0]=70;
    s.x[SHELL]=11;
    s.x[DOOMED]=9;
    s.x[18]=1;
    let g=Game{enemy:122,..Default::default()};
    let z=end_turn(&g,s);
    let mut t=z.state;
    assert_eq!((t.x[0],t.x[SHELL]),(61,21));
    t.hit(0,6);
    t.hit(0,10);
    assert_eq!(t.x[0],45);
    t.hit(0,15);
    assert_eq!(t.x[0],41);
}
