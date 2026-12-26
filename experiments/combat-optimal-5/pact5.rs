// A second class of temporary cost flags for the two unique, generated
// nonattacks. Their lifetime ends on release, exhaust or cleanup.
const BURNING_PACT:u8=77;
const FEEL_NO_PAIN:u8=78;
const CHOOSE_FUEL:u8=16;
const SKILL_GRANT:usize=141;
const POWER_GRANT:usize=142;
const PAIN:usize=143;
fn expire_grant(z:&mut State,k:usize){
    for a in [SKILL_GRANT,POWER_GRANT]{if z.x[a]==1+k as u8{z.x[a]=0}}
}
fn consume_fuel(g:&Game,o:&mut Move,k:usize){
    let z=&mut o.state;
    let bonus=lose_card(g,z,k);
    let id=z.x[WAIT] as usize-1;
    let c=g.cards[id];
    z.x[WAIT]=0;z.x[CHOICE]=0;
    let draw=bonus+match c.kind{
        BURNING_PACT=>2+c.up,
        BRAND=>{z.x[STR]+=1+c.up+z.x[BLOOD];0},
        TRUE_GRIT=>0,
        _=>unreachable!()
    };
    watch_card(z,c);
    fan(z);
    if z.x[NO_DRAW]==0&&draw>0{o.draw=draw;o.after=id}else{add(&mut z.r,id)}
}
