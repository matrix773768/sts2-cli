#[test]
fn counters_are_independent() {
    for j in 0..TYPES {
        let maximum=if TYPES==47 {
            if j+1==TYPES{1}else{(one(j+1)/one(j)-1)as u8}
        }else if j==25{1}else{31};
        let mut q=0;
        for i in 0..maximum{
            add(&mut q,j);
            assert_eq!(q,one(j)*(i+1)as u128);
            for k in 0..TYPES{assert_eq!(count(q,k),if j==k{i+1}else{0})}
        }
        let mut r=q;
        assert!(std::panic::catch_unwind(move ||add(&mut r,j)).is_err());
        for _ in 0..maximum{take(&mut q,j)}
        assert_eq!(q,0)
    }
}
#[test]
fn ordered_memory_refuses_high_indices() {
    let mut g=Game{n:17,..Game::default()};
    g.cards[16].hit=1;
    let mut state=State::default();state.x[LENGTH]=1;
    let mut end=state;end.h=one(16);
    assert!(std::panic::catch_unwind(move ||refresh(&g,&state,&mut end)).is_err())
}
