use crate::*;
pub(crate) const SOUL:u8=203;
pub(crate) const VANTOM:u8=205;
pub(crate) const WOUND:u8=212;
pub(crate) const BECKON:u8=213;
pub(crate) const SLICK:usize=378;
pub(crate) const VAPOR:usize=379;

pub(crate) fn deep_attack(s:State,i:u8)->(u8,u8){
    let m=s.x[PH] as usize;
    if i==VANTOM{
        let k=s.x[BOOST];
        [(8+k,1),(7+k,2),(30+k,1),(0,0)][m]
    }else{
        [(0,0),(18,1),(8,1),(0,0),(15,1)][m]
    }
}
fn token(g:&Game,k:u8)->usize{g.cards[..g.n].iter().position(|c|c.kind==k).unwrap()}
pub(crate) fn tide(g:&Game,s:&mut State,m:u8){
    if g.enemy==VANTOM{
        s.x[PH]=(m+1)%4;
        if m==2{
            for _ in 0..3{add(&mut s.r,token(g,WOUND))}
        }else if m==3{s.x[BOOST]+=2}
    }else{
        s.x[PH]=(m+1)%5;
        s.x[VAPOR]=u8::from(m==3);
        let k=token(g,BECKON);
        if m==0 {
            // A uniform insertion preserves exchangeability in the absence
            // of a known prefix. Do not erase deck memory on other decks.
            assert_eq!(s.x[TOP],0);
            add(&mut s.b,k);add(&mut s.r,k);
        }
        if m==2 {add(&mut s.r,k)}
        if m==4 {s.x[PV]+=3}
    }
}
pub(crate) fn beckon_fees(g:&Game,t:&mut State)->u8{
    let mut paid=0;
    for _ in 0..count(t.h,token(g,BECKON)){
        let fee=pay(&mut t.x,6);
        if fee>0{impact(t);paid+=fee}
        if defeated(&t.x){break}
    }
    paid
}
#[cfg(test)]
mod tests{
    use super::*;
    #[test]
    fn count_separate_hits(){
        let mut s=State::default();s.x[ROOM]=VANTOM;s.x[0]=183;s.x[SLICK]=9;
        s.x[3]=8;s.hit(0,6);assert_eq!(s.x[SLICK],9);
        for _ in 0..9{s.hit(0,8)}
        s.hit(0,8);assert_eq!(s.x[0],166);
    }
    #[test]
    fn hand_fee_and_shield(){
        let mut s=State::default();
        let mut g=Game::default();g.n=1;g.cards[0].kind=BECKON;
        s.x[0]=1;s.x[D]=30;s.h=2;
        s.x[LIFE]=10;s.x[MAX_LIFE]=80;
        assert_eq!(beckon_fees(&g,&mut s),138);
        assert!(defeated(&s.x));assert_eq!(s.x[D],30);
    }
}
