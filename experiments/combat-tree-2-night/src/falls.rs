use crate::*;
pub(crate) const FALLS:u8=206;
pub(crate) const STEAM:usize=381;
const SHATTER:usize=382;
pub(crate) fn falls(s:State)->(u8,u8){
    match s.x[PH] {
        0|3|6=>(0,0),1=>(16,1),2=>(11,1),
        4=>(23+s.x[BOOST],1),5=>(14,1),7=>(s.x[STEAM],1),
        _=>unreachable!()
    }
}
pub(crate) fn eruption(y:&mut [u8;KEYS],m:u8){
    y[PH]=match m{
        0=>{y[STEAM]=20;1}
        1..=5=>{
            y[STEAM]+=3;
            if m==1{y[PW]+=1}
            if m==3{y[0]=y[0].saturating_add(15).min(250)}
            if m==4{y[BOOST]+=5}
            if m==5{1}else{m+1}
        }
        6=>7, // stored amount, no longer an active power
        7=>{y[0]=0;0}
        _=>unreachable!()
    }
}
pub(crate) fn interrupt(y:&mut [u8;KEYS],n:u8){
    if y[PH]>=6{
        // The native 999999999 HP pool only lasts through the next
        // DeathBlow. Encode public damage in these two turns losslessly.
        let paid=u16::from_le_bytes([y[SHATTER],y[SHATTER+1]]).checked_add(n as u16).unwrap().to_le_bytes();
        y[SHATTER..SHATTER+2].copy_from_slice(&paid);
    }else if y[0]>n || y[STEAM]==0{y[0]=y[0].saturating_sub(n)}
    else{
        y[0]=1;y[PH]=6;
        for j in [VUL,WEAK,DRAIN,BOOST,FOE_STR,SHRINK8,DEBIL_T,DOOM_T,POISON_T,SNAP8]{y[j]=0}
    }
}
#[cfg(test)]
mod tests{
    use super::*;
    #[test]
    fn active_or_dormant(){
        let mut s=State::default();s.x[0]=12;s.x[ROOM]=FALLS;
        let mut unarmed=s;unarmed.hit(0,12);assert!(unarmed.won());
        s.x[VUL]=1;s.x[STEAM]=23;
        s.hit(0,12);assert!(!s.won());assert_eq!(s.x[VUL],0);
        s.hit(0,250);s.hit(0,10);assert_eq!(&s.x[SHATTER..SHATTER+2],&[4,1]);
        assert_eq!(falls(s),(0,0));eruption(&mut s.x,6);
        assert_eq!(falls(s),(23,1));eruption(&mut s.x,7);
        assert!(s.won())
    }
}
