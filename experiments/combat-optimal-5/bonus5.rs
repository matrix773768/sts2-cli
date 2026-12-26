// Explicit two-phase continuations for on-kill draw and post-hit effects.
// No player choice may intervene before the entire suspended play returns.
const HORN:usize=77;
const FLOWER:usize=78;
const ON_KILL:u8=48;
fn on_kill(g:&Game,mut s:State,k:usize,verify:bool)->(u64,Mass){
    let kind=g.cards[k].kind;
    assert!(matches!(kind,0|2|5|12|13|14|42|48));
    let mut pull=Move::new(s);pull.draw=1;
    let (d,deals)=branches(g,pull,verify);
    let mut parts=vec![];
    for (y,n) in deals{
        s=y;
        if kind==CINDER&&s.h!=0{
            let mut z=Move::new(y);z.state.x[FORK]=CINDER;z.after=k;z.draw=1;
            let (d2,opts)=special(g,z,verify);
            parts.push((n,d2,opts))
        }else{
            if kind==14{add(&mut s.r,k)}
            add(&mut s.r,k);
            parts.push((n,1,vec![(s,1)]))
        }
    }
    assert_eq!(parts.iter().map(|x|x.0).sum::<u64>(),d);
    conditional(parts)
}
