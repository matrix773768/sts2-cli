// Paid end of the player's decision segment. If an attack can be played,
// disclose its identity and target, resolve it, and allow *only* the forced
// turn transition. No opportunity to spend energy during the continuation.
const PENDULUM:usize=74;
const ASH:usize=75; // one plus the exhaust pile size when the count is needed
const STAMPEDE:usize=76;
const POST_PLAY:u8=47;
fn auto_check(g:&Game,s:State)->bool{
    s.x[STAMPEDE]==1&&(0..g.n).any(|j|count(s.h,j)>0&&g.cards[j].hit!=0)
}
fn post_play(g:&Game,s:State,verify:bool)->(u64,Mass){
    let mut parts=vec![];
    let mut alive:Vec<_>=(0..4).filter(|&j|s.x[loc(HP,j)]>0).collect();
    if verify{alive.reverse()}
    for (k,n) in items(s.h,verify){
        let c=g.cards[k];if c.hit==0{continue}
        assert!(matches!(c.kind,0|2|4|5|6|12|13|14|17|26|30|42|48|SALE));
        assert!(matches!(c.target,1|2));
        for &j in &alive{
            let mut y=s;
            assert_eq!(y.x[CHEAP],0);
            y.x[CHEAP]=k as u8+1;
            let act=if c.target==2{88}else if j<3{88+j as u8}else{93};
            let mut out=play(g,y,act);
            assert_eq!(out.state.x[CHOICE],0);
            assert_eq!(out.state.x[DEFER],0);
            out.state.x[DEFER]=out.cost;
            let (d,opts)=branches(g,out,verify);
            parts.push((n,d,opts))
        }
    }
    conditional(parts)
}
