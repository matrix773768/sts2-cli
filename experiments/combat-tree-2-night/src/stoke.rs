// Single normal Stoke in a small deck without reactive hand exhaust draws.
// Retain the ordered identifiers even when the zones count identical prints.
pub const STOKE_ROOM:u8=196;
pub fn stoke_size(m:&Move)->Option<u8>{
    let k=m.state.x[FORK];
    if m.state.x[ROOM]==STOKE_ROOM && (217..=220).contains(&k){Some(k-216)}else{None}
}
pub(crate) fn stoke_lock(s:&State,c:Card)->bool{
    if c.kind==SHELVED{
        return s.x[ROOM]!=STOKE_ROOM || c.up>0 || s.x[378]!=0 || size(s.h)>5
    }
    if s.x[ROOM]!=STOKE_ROOM || s.x[378]==0{return false}
    matches!(c.kind,17|42|69|70|75|77|80|83|84|85|100..=102|123..=126|49|65|37|
            98|99|51|40|76|94|95)
}
fn stoke_at(k:u8)->Result<Card,Fault>{
    if k<=33{return attack_at(k)}
    if k<=60{
        // Retain distinct names for hand, discard, reshuffle and choices.
        let i=k-33;
        let mut c=skill_at(95+i)?;
        c.kind=match i{1=>98,7=>99,12=>51,15=>40,17=>76,19=>94,20=>95,_=>c.kind};
        return Ok(c)
    }
    if k<=78{return result_at(64+k-60)}
    Err(Fault::Illegal)
}
fn stoke_view(g:&Game,s:&State)->Result<Game,Fault>{
    let n=usize::from(s.x[383]>>4);
    if n==0||n>g.n||n+4>TYPES||g.razor{return Err(Fault::Unsupported)}
    let mut t=g.clone();t.n=n;t.strikes=s.x[383]&15;
    for &k in &s.x[378..382]{
        if k==0{break}
        let c=stoke_at(k)?;
        if !t.cards[..t.n].contains(&c){t.cards[t.n]=c;t.n+=1}
        t.strikes+=strike(c.kind)as u8;
    }
    Ok(t)
}
fn stoke_open(g:&Game,mut s:State,mut ticket:u64,n:u8)->Result<State,Fault>{
    if g.n>12||g.strikes>15||s.h!=0||s.x[383]!=0||s.x[CHEAP]!=0||s.x[LIVE]!=0{
        return Err(Fault::Unsupported)
    }
    s.x[383]=g.n as u8*16+g.strikes;
    for i in (0..n).rev(){s.x[378+i as usize]=1+(ticket%78)as u8;ticket/=78}
    let t=stoke_view(g,&s)?;
    for i in 0..usize::from(n){
        let c=stoke_at(s.x[378+i])?;
        let j=t.cards[..t.n].iter().position(|&q|q==c).unwrap();
        if strike(c.kind){s.x[STRIKE_MASK+j/8]|=1<<(j%8)}
        add(&mut s.h,j);
    }
    Ok(s)
}
#[test]
fn ordered_replacement_with_repetition(){
    let mut g=Game::default();g.n=2;g.enemy=4;
    g.cards[0]=Card{kind:SHELVED,energy:1,hit:0,block:0,target:0,up:0};
    g.cards[1]=attack_at(1).unwrap();
    let mut s=State::default();s.x[ROOM]=STOKE_ROOM;s.x[18]=3;s.x[HP]=70;s.x[ASH]=1;
    let mut distinct=std::collections::BTreeSet::new();
    for k in 1..=78{let c=stoke_at(k).unwrap();assert!(distinct.insert(c.kind));}
    for n in 0..=5u8{
        s.h=one(0)+one(1)*n as u128;
        let mut left=[0;96];let mut right=[0;96];
        let a=legal(&g,s,&mut left);let b=auditor_menu(&g,s,&mut right);
        assert_eq!(left[..a].contains(&1),n<=4);
        assert_eq!(right[..b].contains(&1),n<=4);
        if n==5{continue}
        let m=play(&g,s,1);
        assert_eq!(m.state.x[ASH],n+1);
        assert_eq!(m.state.r,one(0));
        assert_eq!(m.state.x[E],2);
        assert_eq!(m.state.h,0);
        if n==0{assert_eq!(generation_mass(&m),None);continue}
        let den=78u64.pow(n as u32);
        assert_eq!(generation_mass(&m),Some(den));
        assert!(reveal_generation(&g,m,den).is_err());
        let mut keys=vec![0,den-1,den/2,den/9,den/23,den-78];
        if n<=2{keys.extend(0..den);}
        for k in keys{
            let row=reveal_generation(&g,m,k).unwrap();
            let y=stoke_view(&g,&row).unwrap();
            assert_eq!(size(row.h),n);
            assert_eq!(row.x[378..378+n as usize].iter().fold(0,|a,&b|a*78+u64::from(b)-1),k);
            if k==0{assert_eq!(count(row.h,1),n);assert_eq!(y.n,2)}
            if k==den-1{assert_eq!(count(row.h,2),n);assert_eq!(y.n,3)}
            let a=legal(&y,row,&mut left);let b=auditor_menu(&y,row,&mut right);
            left[..a].sort();right[..b].sort();assert_eq!(left[..a],right[..b]);
            assert!(!left[..a].contains(&1));
        }
    }
}
