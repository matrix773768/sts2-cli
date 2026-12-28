// The draw immediately after Beckon is wider than the known prefix.
// Inserting before one of the k known cards consumes a draw for sure.
// The other N+1-k gaps leave the tail uniformly shuffled with Beckon.
pub(crate) const INSERT:usize=380;
pub(crate) fn insert_then_deal(g:&Game,mut m:Move,audit:bool)->(u64,Mass){
    let s=&mut m.state;
    let head=core::mem::take(&mut s.x[INSERT]);
    let total=size(s.b);
    assert!(head>0 && head<=4 && total>head && m.turn && s.x[ROOM]==SOUL);
    assert!(m.draw.min(10-size(s.h))>head);
    assert_eq!((s.x[AUTOSTRIKE],s.x[RECOVER],s.x[FORK],s.x[ABACUS]),(0,0,0,0));
    let (d0,v0)=plain_branches(g,m,audit);
    let k=token(g,BECKON);
    push_top(&mut m.state,k);
    let (d1,v1)=plain_branches(g,m,audit);
    conditional(vec![((total-head) as u64,d0,v0),(head as u64,d1,v1)])
}

#[test]
fn uniform_gaps(){
    let mut g=Game::default();g.n=4;g.enemy=SOUL;g.cards[3].kind=BECKON;
    let mut s=State::default();s.x[ROOM]=SOUL;s.x[0]=180;
    s.b=one(0)+one(1)*2+one(2)*2;
    push_top(&mut s,0);
    tide(&g,&mut s,0);
    let mut m=Move::new(s);m.turn=true;m.draw=2;
    // Independent order: the first known card plus a uniformly
    // permuted four-card tail, then six possible insertion positions.
    let mut census=std::collections::BTreeMap::<u128,u64>::new();
    for first in 1..=2{
        for pos in 0..=5{
            let other=if pos<2{3}else{first};
            *census.entry(one(0)+one(other)).or_default()+=1;
        }
    }
    for audit in [false,true]{
        let (d,v)=branches(&g,m,audit);
        assert_eq!(v.len(),census.len());
        for (z,w) in v{
            assert_eq!(z.x[INSERT],0);
            assert_eq!(z.x[TOP],0);
            assert_eq!(census[&z.h]*d,12*w)
        }
    }
}
