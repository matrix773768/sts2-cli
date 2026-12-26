// Hand-bound effects and charges that persist until a later turn.
// The potion menu is ordered. A pair is replaced with the remaining
// single code on consumption or discard.
const MANTLE:usize=104;
const CONSEQUENCE:usize=105;
const BANK:usize=106;
const ROUGE:usize=107;
const BUCKLE:usize=108;
const RADIANCE:usize=109;
const FORESEE:u8=14;
const SLEEP:u8=53;
const SHAWL:u8=54;
fn unplayable(c:Card)->bool{ethereal(c)||c.kind==SLEEP||c.kind==INFECTION||c.kind==BLADE}
fn pair(id:u8)->Option<(u8,u8)>{
    match id{12=>Some((3,1)),13=>Some((3,8)),20=>Some((18,19)),22=>Some((21,6)),_=>None}
}
fn extract(z:&mut State,j:usize){
    assert_eq!(z.x[TOP],0);
    take(&mut z.b,j);
    if size(z.h)==10{add(&mut z.r,j)}else{add(&mut z.h,j)}
    z.x[CHOICE]=0;
}
fn late_start(y:&mut [u8;KEYS]){
    y[D]+=y[BANK];y[BANK]=0;
    if y[ROUGE]>0{
        y[ROUGE]-=1;
        if y[ROUGE]==0{y[STR]+=1;y[DEX]+=1}
    }
    if y[RADIANCE]>0{y[E]+=1;y[RADIANCE]-=1}
}
