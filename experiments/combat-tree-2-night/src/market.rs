// Included inside generation. IDs on the wire index the sorted native catalog.
// All ordered triples are possible. The resolver is deliberately a restricted
// policy, not an assertion that the rest of the responses are dominated.
pub const BLUE:u8=51;
pub const WHITE:u8=52;
pub const BLUE_FORK:u8=206;
pub const WHITE_FORK:u8=207;
pub const BLUE_DEALS:u64=27*26*25;
pub const WHITE_DEALS:u64=51*50*49;
pub fn market_rank(den:u64,ids:[u8;3])->Result<u64,Fault>{
    match den {
        BLUE_DEALS=>menu_rank(ids,27,95),
        WHITE_DEALS=>menu_rank(ids,51,127),
        _=>Err(Fault::Illegal)
    }
}
fn catalog_at(id:u8)->Result<Card,Fault>{
    let (kind,energy,hit,block,target)=match id{
        /* CATALOG */
        _=>return Err(Fault::Unsupported)
    };
    Ok(Card{kind,energy,hit,block,target,up:0})
}
fn post_drink(s:&mut State){
    if s.x[BUCKLE]!=0 && s.x[POT]==0{s.x[DEX]+=2;s.x[BUCKLE]=0}
    if s.x[TRINKET]!=0{s.x[TRINKET_END]+=3;s.x[STR]+=3}
}
fn suit(fork:u8)->Option<(u8,u8)>{
    match fork{BLUE_FORK=>Some((96,27)),WHITE_FORK=>Some((128,51)),_=>None}
}
fn grade(g:&Game,s:&State,id:u8,threat:i32)->i32{
    let Ok(c)=catalog_at(id) else{return 0};
    let Ok(j)=slot(g,c) else{return 0};
    if size(s.h)>=10 || s.x[CHEAP]!=0 || (j<g.n && s.x[GLYPH+j]!=0){return 0}
    let lack=threat.max(0);
    let free_draw=if s.x[NO_DRAW]!=0{0}else{(9-size(s.h)).min(3) as i32};
    let value=match c.kind{
        9=>16+4*30.min(lack),86=>35+4*12.min(lack),79=>4+4*16.min(lack),
        15=>17+4*8.min(lack),7=>21+4*8.min(lack)+6*free_draw.min(1),
        32=>18+4*6.min(lack),41=>28,28=>15+3*9.min(lack),
        10=>if s.x[E]<2{26}else{8},18=>12+free_draw*8,81=>8,
        103=>44+18*(1..4).filter(|&j|s.x[loc(HP,j)]>0).count() as i32,
        104=>17+4*4.min(lack)+6*free_draw.min(1),105=>25+6*free_draw.min(1),
        106=>11,107=>12+free_draw*9,108=>5+3*size(s.b) as i32,
        109=>28,110=>if s.x[E]<2{4}else{9},111=>42,112=>14+free_draw*11,
        113=>56,114=>21+4*11.min(lack),115=>45,16=>27,117=>25,
        _=>return 0
    };
    // Do not put another attack into an automatic-play or duplicate queue.
    if c.hit!=0 && g.cards[..g.n].iter().any(|c|matches!(c.kind,49|94|51|126|125)){return 0}
    // Preserve a total priority order independent of offer order or rivals.
    value*256+(255-id) as i32
}
fn pressure(g:&Game,s:State)->i32{
    let mut t=0;
    for j in 0..5{
        if s.x[loc(HP,j)]>0{let (d,n)=intent_damage(g.enemy,s,j);t+=i32::from(d)*i32::from(n);}
    }
    t-armor(&s.x) as i32
}
pub fn pickup(g:&Game,s:State)->Option<u8>{
    if s.x[CHOICE]!=OFFER_CHOICE || s.x[LIVE]<96{return None}
    let t=pressure(g,s);let mut best=(0,101);
    for i in 0..3{
        let v=grade(g,&s,s.x[LIVE+i],t);
        if v>best.0{best=(v,98+i as u8)}
    }
    Some(best.1)
}
/// Given a fixed visible response, exactly marginalize offers with the
/// same successor. For item i there are three possible positions and an
/// ordered pair below i. Nonresponses use the all-pass triples.
pub fn resolve_market(g:&Game,m:Move)->Option<(u64,Mass)>{
    let (base,n)=suit(m.state.x[FORK])?;
    let d=generation_mass(&m).unwrap();
    let mut s=m.state;s.x[FORK]=0;
    let t=pressure(g,s);
    let mut order=(base..base+n).map(|x|(grade(g,&s,x,t),x)).filter(|v|v.0>0).collect::<Vec<_>>();
    order.sort_unstable_by(|a,b|b.cmp(a));
    post_drink(&mut s);
    let mut left=n as u64;let mut v=Vec::new();
    for (_,i) in order{
        if left<3{break}
        v.push((give(g,s,i).expect("certified grant"),3*(left-1)*(left-2)));
        left-=1;
    }
    if left>=3{v.push((s,left*(left-1)*(left-2)))}
    assert_eq!(d,v.iter().map(|x|x.1).sum::<u64>());
    Some((d,v))
}
#[cfg(test)]
mod market_tests{
    use super::*;
    #[test]
    fn compare_every_triple(){
        for fork in [BLUE_FORK,WHITE_FORK] {
            let mut g=Game::default();g.n=1;g.enemy=100;
            let mut s=State::default();s.h=2;s.x[0]=32;s.x[FORK]=fork;
            let m=Move::new(s);
            let (d,expected)=resolve_market(&g,m).unwrap();
            let mut cnt=vec![0u64;expected.len()];
            assert!(expected.len()>5);
            for i in 0..d{
                let b=reveal_generation(&g,m,i).unwrap();
                assert_eq!(market_rank(d,b.x[LIVE..LIVE+3].try_into().unwrap()),Ok(i));
                let a=pickup(&g,b).unwrap();
                let outcome=choose_offer(&g,b,a).unwrap().state;
                let j=expected.iter().position(|r|r.0==outcome).unwrap();
                cnt[j]+=1;
            }
            for j in 0..cnt.len(){assert_eq!(cnt[j],expected[j].1)}
            assert_eq!(market_rank(d,[96,96,97]),Err(Fault::Illegal));
            assert_eq!(reveal_generation(&g,m,d),Err(Fault::Illegal));
        }
    }
}
