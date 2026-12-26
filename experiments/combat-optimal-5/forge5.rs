// Upgrades are ordinary public card types. Hold Armaments aside while the
// choice is active. An upgrade may combine with existing upgraded copies.
const ARMAMENTS:u8=98;
const UPGRADE_CHOICE:u8=17;
fn upgrade_target(g:&Game,j:usize)->Option<usize>{
    let c=g.cards[j];
    if c.up!=0{return None}
    (0..g.n).find(|&k|g.cards[k].kind==c.kind&&g.cards[k].up==1)
}
fn forge_one(g:&Game,s:&mut State,j:usize){
    let k=upgrade_target(g,j).unwrap();
    take(&mut s.h,j);add(&mut s.h,k);
    if s.x[CHOICE]==UPGRADE_CHOICE{
        add(&mut s.r,s.x[WAIT]as usize-1);
        s.x[WAIT]=0;s.x[CHOICE]=0;fan(s)
    }
}
fn forge(g:&Game,s:&mut State,k:usize,sweep:bool){
    let mut number=0;let mut pick=0;
    for j in 0..g.n{
        if count(s.h,j)==0||upgrade_target(g,j).is_none(){continue}
        if sweep{for _ in 0..count(s.h,j){forge_one(g,s,j)}}
        else{number+=count(s.h,j);pick=j}
    }
    if number==1{forge_one(g,s,pick)}
    if number>1{s.x[CHOICE]=UPGRADE_CHOICE;s.x[WAIT]=k as u8+1}
}
