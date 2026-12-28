// A10, v0.113.0, standard mode. All extra bytes participate in Eq/Hash.
// x[0] remains positive for every live boss. x[374] stores HP beyond 255.
use crate::*;
pub(crate) const ABOVE:usize=374;
pub(crate) const RINGING:usize=375;
pub(crate) const PLOW:usize=376;
pub(crate) const BEAST:u8=201;
pub(crate) fn beast_attack(s:State)->(u8,u8){
    let k=s.x[BOOST];
    match s.x[PH]{0|2|3=>(0,0),1=>(20+k,1),4=>(17+k,1),5=>(19+k,1),_=>unreachable!()}
}
pub(crate) fn beast_step(y:&mut [u8;KEYS],m:u8){
    y[RINGING]=0;
    y[PH]=match m{
        0=>{y[PLOW]=160;1}
        1=>{assert!(y[PLOW]>0);y[BOOST]+=2;1}
        2=>3,
        3=>{y[RINGING]=1;4}
        4=>5,
        5=>{y[BOOST]+=4;3}
        _=>unreachable!()
    }
}
pub(crate) fn high_hit(y:&mut [u8;KEYS],paid:u8){
    let remain=(u16::from(y[0])+u16::from(y[ABOVE])).saturating_sub(u16::from(paid));
    y[0]=remain.min(255) as u8;
    y[ABOVE]=remain.saturating_sub(255) as u8;
    // STAMP sets a threshold. It never stuns by itself. A subsequent
    // unblocked hit interrupts PLOW, including at exactly 160 HP.
    if paid>0 && remain!=0 && remain<=u16::from(y[PLOW]){
        y[PLOW]=0;
        y[BOOST]=0;
        y[strength_lane(0)]=0;
        y[DRAIN]=0;
        y[PH]=2;
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn high_and_power(){
        let mut a=State::default();
        a.x[0]=255;
        a.x[ABOVE]=7;
        a.hit(0,6);
        assert_eq!([a.x[0],a.x[ABOVE]],[255,1]);
        let b=a;
        a.hit(0,1);assert!(!a.won() && a!=b && a.x[0]==255);
        a.hit(0,95);assert_eq!(a.x[0],160);
        beast_step(&mut a.x,0);
        a.x[SHIELD]=1;a.hit(0,1);
        assert_eq!(a.x[PH],1);
        a.hit(0,1);assert_eq!(a.x[PH],2);
        let mut x=b;
        beast_step(&mut x.x,0);x.hit(0,95);assert_eq!(x.x[PH],1);
        x.hit(0,1);assert_eq!(x.x[PH],2);
        x.hit(0,160);assert!(x.won());
    }
}
