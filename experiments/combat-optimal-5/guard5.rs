// Extra block listeners. The admission set is in math5.Game. Only card
// gains occur in these subdomains. There is one possible Unmovable and
// history includes gains which took place before the power was played.
const PERSIST:u8=100;
const DOUBLE_GUARD:u8=101;
const RETALIATE:u8=102;
const HOLD_BLOCK:usize=153;
const DOUBLE_FIRST:usize=154;
const ATTEMPT:usize=155; // 0 not tracked, 1 fresh, 2 consumed
const BLOCK_HIT:usize=156;
const BANK_HIGH:usize=157;
fn armor(x:&[u8;KEYS])->u16{x[D]as u16+256*x[BANK_HIGH]as u16}
fn set_guard(x:&mut[u8;KEYS],a:u16){
    let v=a.min(999);x[D]=v as u8;x[BANK_HIGH]=(v>>8)as u8;
}
fn card_gain(z:&mut State,value:u8,times:u8){
    if value==0{return}
    let d=if z.x[DOUBLE_FIRST]!=0&&z.x[ATTEMPT]==1{2}else{1};
    if z.x[ATTEMPT]!=0{z.x[ATTEMPT]=2}
    for _ in 0..times{
        let mut pay=value as u16*d;
        if z.x[BRACE]>0{pay*=2;z.x[BRACE]=0}
        let n=armor(&z.x)+pay;
        set_guard(&mut z.x,n);
        if z.x[BLOCK_HIT]!=0{z.hit(0,z.x[BLOCK_HIT]);if z.won(){break}}
    }
}
fn start_guard(y:&mut[u8;KEYS],incoming:u16){
    if y[ATTEMPT]!=0{y[ATTEMPT]=1}
    let keep=if y[HOLD_BLOCK]!=0{armor(y).saturating_sub(incoming)}else{0};
    set_guard(y,keep)
}
