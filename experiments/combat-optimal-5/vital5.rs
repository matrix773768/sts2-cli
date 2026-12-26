// Separate finite-life calibration. Admitted interactions only: physical
// Ruby hits, self damage, threshold, no recoil or ally redirects.
// Account for HP events in source order, including later hits after a revival.
const LIFE:usize=120;
const MAX_LIFE:usize=121;
const SKULL:usize=122;
const TRACKED:usize=123;
const VICIOUS:usize=124;
const WIND:u8=64;
const HUNGER:u8=65;
const FAIRY:u8=23;
const LOSS_PENALTY:u8=128;
fn pay(y:&mut [u8;KEYS],n:u8)->u8{
    if y[MAX_LIFE]==0{return n}
    let lost=y[LIFE].min(n);
    if lost==0{return 0}
    y[LIFE]-=lost;
    if y[SKULL]==1 && y[LIFE]<=y[MAX_LIFE]/2{y[STR]+=3;y[SKULL]=2}
    if y[LIFE]>0{return lost}
    if y[POT]==FAIRY{
        y[POT]=0;y[LIFE]=((y[MAX_LIFE]as u16*3/10)as u8).max(1);
        assert_eq!(y[SKULL],0);return lost
    }
    lost+LOSS_PENALTY
}
fn defeated(y:&[u8;KEYS])->bool{y[MAX_LIFE]>0&&y[LIFE]==0}
fn life_turn(g:&Game,s:State,out:&mut Move){
    assert_eq!(s.x[PET]+s.x[GRIP]+s.x[THORNS],0);
    let mut armor=s.x[D];out.cost=0;
    for j in 0..4{
        let (hit,n)=intent_damage(g.enemy,s,j);
        for _ in 0..n{
            out.cost+=pay(&mut out.state.x,hit.saturating_sub(armor));
            armor=armor.saturating_sub(hit);
            if defeated(&out.state.x){return}
        }
    }
}
