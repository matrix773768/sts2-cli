use crate::*;
pub(crate) const KIN:u8=202;
pub(crate) const ROOM:usize=377;
pub(crate) fn circle_attack(m:usize,j:usize)->(u8,u8) {
    if j==2 {
        [(9,1),(9,1),(3,3),(0,0)][m%4]
    }else{
        [(0,0),(5,1),(2,2)][(m+j)%3]
    }
}
pub(crate) fn circle_step(y:&mut [u8;KEYS],m:u8){
    y[PH]=(m+1)%12;
    for j in 0..2{
        if y[j]!=0 && (m as usize+j)%3==0{y[strength_lane(j)]+=3}
    }
    y[FRAIL]=y[FRAIL].saturating_sub(1);
    if y[2]>0 {
        match m%4{
            0=>y[FRAIL]+=1,1=>y[PW]+=1,3=>y[strength_lane(2)]+=3,_=>()
        }
    }
}
#[cfg(test)]
mod tests{
    use super::*;
    #[test]
    fn leaders(){
        let mut a=State::default();
        a.x[..3].copy_from_slice(&[62,63,199]);
        a.x[ROOM]=KIN;
        a.hit(1,63);assert!(!a.won());
        a.hit(2,199);assert!(a.won());
        a.x[ROOM]=0;assert!(!a.won());
    }
}
