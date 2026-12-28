// Single Orobic Acid. Printed identities stay in public state through the
// discard and reshuffle. Rebuild from the original prefix, never a sibling.
const ACID:u8=215;
const ACID_COUNT:u64=33*27*18;
fn acid_cards(s:&State)->Result<[Card;3],Fault>{
    let [a,b,c]=[s.x[378],s.x[379],s.x[380]];
    if !(1..=33).contains(&a)||!(1..=27).contains(&b)||!(1..=18).contains(&c){
        return Err(Fault::Unsupported)
    }
    Ok([attack_at(a)?,skill_at(95+b)?,result_at(64+c)?])
}
fn acid_view(g:&Game,s:&State)->Result<Game,Fault>{
    let n=(s.x[381]>>4)as usize;
    if n==0||n+3>TYPES||g.n<n||g.razor{return Err(Fault::Limit)}
    let mut t=g.clone();t.n=n;t.strikes=s.x[381]&15;
    for c in acid_cards(s)?{
        if !t.cards[..t.n].contains(&c){t.cards[t.n]=c;t.n+=1}
        t.strikes+=strike(c.kind)as u8;
    }
    Ok(t)
}
fn acid_receive(g:&Game,mut s:State,k:u64)->Result<State,Fault>{
    if size(s.h)>7||s.x[ROOM]!=197||s.x[381]!=0||g.n>13||g.strikes>15||
        s.x[CHEAP]!=0||s.x[LIVE]!=0||s.x[SKILL_GRANT]!=0||s.x[POWER_GRANT]!=0 {
        return Err(Fault::Unsupported)
    }
    s.x[381]=g.n as u8*16+g.strikes;
    s.x[378]=1+(k/(27*18))as u8;
    s.x[379]=1+(k/18%27)as u8;
    s.x[380]=1+(k%18)as u8;
    let t=acid_view(g,&s)?;
    for (i,c) in acid_cards(&s)?.iter().enumerate(){
        let j=t.cards[..t.n].iter().position(|z|z==c).unwrap();
        if strike(c.kind){s.x[STRIKE_MASK+j/8]|=1<<(j%8)}
        add(&mut s.h,j);
        if c.kind!=WIND && !(i==1 && s.x[379]==7){
            s.x[[CHEAP,SKILL_GRANT,POWER_GRANT][i]]=1+j as u8
        }
    }
    Ok(s)
}
// The action subset is independent of the chance law. Retain all cards in
// their actual zones even if this player cannot safely execute them yet.
pub(crate) fn acid_lock(s:State,c:Card)->bool{
    s.x[ROOM]==197 && s.x[378]!=0 &&
    (matches!(c.kind,42|69|70|75|77|80|83|84|85|100..=102|123..=126|49|65|37)
        || c.kind==17 && s.x[378]==22)
}
#[test]
fn acid_full_cartesian(){
    let mut g=Game::default();g.n=2;g.enemy=4;g.strikes=1;
    g.cards[0]=attack_at(19).unwrap();g.cards[1]=skill_at(97).unwrap();
    let mut s=State::default();s.x[ROOM]=197;s.h=one(0)+one(1);s.x[E]=3;
    s.x[HP]=60;s.x[120]=70;s.x[121]=80;s.x[POT]=53;s.x[ASH]=1;
    let m=play(&g,s,82);assert_eq!(generation_mass(&m),Some(ACID_COUNT));
    assert!(reveal_generation(&g,m,ACID_COUNT).is_err());
    for k in 0..ACID_COUNT{
        let t=reveal_generation(&g,m,k).unwrap();
        assert_eq!(t.x[26],0);
        assert_eq!(size(t.h),5);
        assert_eq!(k,((u64::from(t.x[378])-1)*27+u64::from(t.x[379])-1)*18+u64::from(t.x[380])-1);
        assert_eq!(t.x[CHEAP]==0,t.x[378]==33);assert_eq!(t.x[SKILL_GRANT]==0,t.x[379]==7);
        assert_ne!(t.x[POWER_GRANT],0);
        let y=acid_view(&g,&t).unwrap();
        assert_eq!(y.n,5-usize::from(t.x[378]==19)-usize::from(t.x[379]==2));
        assert_eq!(acid_view(&y,&t).unwrap().strikes,y.strikes);
        let mut left=[0;96];let mut right=[0;96];
        let l=legal(&y,t,&mut left);let r=auditor_menu(&y,t,&mut right);
        left[..l].sort();right[..r].sort();
        assert_eq!(left[..l],right[..r]);
    }
    s.h=one(0)*8;
    let mut left=[0;96];let mut right=[0;96];
    let l=legal(&g,s,&mut left);let r=auditor_menu(&g,s,&mut right);
    assert!(!left[..l].contains(&82)&&!right[..r].contains(&82));
}
