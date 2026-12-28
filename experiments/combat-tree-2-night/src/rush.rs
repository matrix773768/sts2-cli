// Dedicated layout. Priceable attack pairs occupy slots 0..13. 14/15 are
// unreachable before the public reveal. With a duplicate they become the
// marked-price bins for the two levels. Otherwise they are the new attack
// and its upgrade. The other twelve include two discounted basic Strikes.
pub(crate) fn rush(g:&Game)->bool{
    g.enemy==FALLS && !g.razor && g.n==26 &&
    g.cards[..14].iter().enumerate().all(|(k,c)| c.kind==[0,2,19,26,29,31,43][k/2] && c.up==k as u8%2)
    && g.cards[16..26].iter().map(|c|c.kind).eq([52,52,14,14,1,7,51,76,123,3])
}
fn up_attack(i:u8)->Result<Card,Fault>{
    let (kind,energy,hit,block,target)=match i{
/* UPGRADE */
        _=>return Err(Fault::Illegal)
    };
    Ok(Card{kind,energy,hit,block,target,up:1})
}
fn found(g:&Game,c:Card)->usize{
    (0..14).step_by(2).chain([18]).find(|&k|g.cards[k].kind==c.kind).unwrap_or(14)
}
fn viewed(g:&Game,i:u8)->Result<Game,Fault>{
    let (base,up)=(attack_at(i)?,up_attack(i)?);
    let k=found(g,base);
    let mut child=g.clone();
    if k!=14{
        assert_eq!(g.cards[k],base);
        assert_eq!(g.cards[k+1],up);
    }
    if k!=18 {
        child.cards[14]=base;child.cards[15]=up;
        if k!=14{
            assert_eq!((base.energy,up.energy),(1,1));
            child.bins[14]=k as u8+1;child.bins[15]=k as u8+2;
        }
    }
    // Idempotent view for public queries.
    child.strikes=6+strike(base.kind)as u8;
    Ok(child)
}
fn draw_weapon(g:&Game,mut s:State,i:u8)->Result<State,Fault>{
    assert!(rush(g)&&s.x[LIVE]==0&&s.x[CHEAP]==0);
    let c=attack_at(i)?;
    let k=found(g,c);
    assert!(size(s.h)<10 && count(s.h|s.b|s.r,14)+count(s.h|s.b|s.r,15)==0);
    if k<14{
        partition_price(&mut s,k,14);
        partition_price(&mut s,k+1,15);
    }
    if k==14 && strike(c.kind){s.x[STRIKE_MASK+1]|=192}
    add(&mut s.h,k);
    s.x[LIVE]=i;
    if c.kind!=WIND{s.x[CHEAP]=1+k as u8}
    Ok(s)
}
// Joss Paper draws after the grant has entered the hand. Unceasing Top
// sees the new hand, not the instant just after the skill left it.
pub(crate) fn rush_joss(g:&Game,mut m:Move,audit:bool)->(u64,Mass){
    assert_eq!(m.draw,1);m.state.x[FORK]=0;
    let mut parts=Vec::new();
    for x in 1..=33{
        let i=if audit{34-x}else{x};
        let mut q=m;
        q.state=draw_weapon(g,m.state,i).unwrap();
        let child=viewed(g,i).unwrap();
        let (d,v)=plain_branches(&child,q,audit);
        parts.push((1,d,v))
    }
    conditional(parts)
}
#[test]
fn wide_grants_after_discount(){
    let mut g=Game{enemy:FALLS,n:26,strikes:6,..Game::default()};
    for (j,c)in [0,2,19,26,29,31,43,212,52,14,1,51,123].into_iter().enumerate(){
        g.cards[2*j].kind=c;g.cards[2*j+1].kind=c;g.cards[2*j+1].up=1;
    }
    g.cards[21].kind=7;g.cards[23].kind=76;g.cards[25].kind=3;
    for (k,i)in [(4,12),(6,23),(8,17),(10,13),(12,26),(18,1)]{
        g.cards[k]=attack_at(i).unwrap();
        g.cards[k+1]=up_attack(i).unwrap()
    }
    let mut s=State::default();s.x[HP]=200;s.x[ROOM]=FALLS;s.x[E]=3;
    s.x[MARK+4]=1;s.x[MARK+7]=1;s.r=one(4)+one(7);s.b=2*one(0)+one(2);
    for i in 1..=33 {
        let t=draw_weapon(&g,s,i).unwrap();
        let h=viewed(&g,i).unwrap();
        assert_eq!(size(t.h),1);
        assert_eq!(h.cards[t.h.trailing_zeros()as usize/5],attack_at(i).unwrap());
        if i==12{assert_eq!(t.r,one(14)+one(7));assert_eq!(h.bins[14],5)}
        if i==23{assert_eq!(t.r,one(4)+one(15));assert_eq!(h.bins[15],8)}
    }
    let mut m=Move::new(s);m.draw=1;m.state.x[FORK]=DIRECT_FORK;
    for physical in [false,true]{
        let (d,v)=branches(&g,m,physical);
        assert_eq!((d,v.len()),(99,66));assert!(v.iter().all(|(x,_)|size(x.h)==2))
    }
}
