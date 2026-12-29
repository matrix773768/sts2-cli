
#[test]
fn thorns_kill_spawns_after_three_hits() {
    let g=Game{enemy:PHROG,..Default::default()};
    let mut s=State::default();
    s.x[0]=9;
    s.x[LIFE]=80;
    s.x[MAX_LIFE]=80;
    s.x[PH]=1;
    s.x[THORNS]=3;
    let mut m=Move::new(s);
    resolve_hits(&g,s,&mut m,0);
    assert_eq!((m.cost,m.state.x[LIFE]),(15,65));
    assert!(!m.state.won());
    assert_eq!(m.state.x[FORK],BROOD);
    let (d,rows)=spawn_mass(&g,m,false);
    assert_eq!(d,120);
    assert_eq!(rows.len(),120);
    assert!(rows.iter().all(|(v,n)| *n==1 && v.x[PH]==2 && v.x[57]>0));
}
