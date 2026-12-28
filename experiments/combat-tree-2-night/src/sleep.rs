use crate::*;
pub(crate) const MATRON:u8=204;
pub(crate) const DRAINED:usize=380;
pub(crate) fn siphon(y:&[u8;KEYS])->u8{if y[ROOM]==MATRON{y[DRAINED]}else{0}}
pub(crate) fn matron(s:State)->(u8,u8){
    let k=s.x[BOOST];
    match s.x[PH] {
        0..=3|7=>(0,0),
        4=>(21+k,1),5=>(10+k,2),6=>(14+k,1),
        _=>unreachable!()
    }
}
pub(crate) fn sleep_cycle(y:&mut [u8;KEYS],m:u8){
    // The temporary unsigned credits remain on their usual expiry schedule.
    // Siphon is a permanent debit. Subtract it once before each multiplier.
    match m {
        0|1=>{y[SHIELD]=12-m;y[PH]=m+1},
        2|3=>y[PH]=4,
        4|5=>y[PH]=m+1,
        6=>{y[PH]=7;y[SHIELD]=14}
        7=>{y[BOOST]+=2;y[DRAINED]+=2;y[PH]=4}
        _=>unreachable!()
    }
}
#[cfg(test)]
mod tests{
    use super::*;
    #[test]
    fn arousal(){
        let mut s=State::default();
        s.x[0]=233;s.x[ROOM]=MATRON;s.x[SHIELD]=12;
        s.hit(0,12);assert_eq!(s.x[PH],0);
        let mut timed=s;
        s.hit(0,1);assert_eq!(s.x[PH],3);sleep_cycle(&mut s.x,3);
        for m in 0..3 {timed.x[SHIELD]=0;sleep_cycle(&mut timed.x,m)}
        assert_eq!(matron(s),(21,1));assert_eq!(matron(timed),(21,1));
        for m in 4..8 {s.x[SHIELD]=0;sleep_cycle(&mut s.x,m)}
        assert_eq!(matron(s),(23,1));assert_eq!(s.x[DRAINED],2)
    }
}
