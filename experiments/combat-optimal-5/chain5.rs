// Reusable effects for generated and printed cards. Hand removals are
// explicit events. Non-attacks are snapshotted before Second Wind starts.
const WALL:u8=79;
const BRAND:u8=80;
const RITUAL_CARD:u8=81;
const OFFER:u8=82;
const DOMINATE:u8=83;
const TRUE_GRIT:u8=84;
const SECOND_WIND:u8=85;
const FLAME_BARRIER:u8=86;
const STONE_ARMOR:u8=87;
const DEMON_FORM:u8=88;
const PYRE:u8=89;
const CRUELTY:u8=90;
const RUPTURE:u8=91;
const FASTEN:u8=92;
const HEAT:usize=144;
const FORM:usize=145;
const BONUS_ENERGY:usize=146;
const CRUEL:usize=147;
const BLOOD:usize=148;
const FAST:usize=149;
fn lose_card(g:&Game,z:&mut State,k:usize)->u8{
    if g.cards[k].kind==DRUM{z.x[E]+=2+g.cards[k].up}
    take(&mut z.h,k);
    expire_grant(z,k);
    if z.x[CHEAP]==1+k as u8{z.x[CHEAP]=0}
    z.x[USED]=1;
    z.x[D]+=z.x[PAIN];
    exhaust_draw(z)
}
fn sweep(g:&Game,z:&mut State,c:Card){
    let mut block=5+2*c.up+z.x[DEX];
    if z.x[FRAIL]>0{block=block*3/4}
    for j in 0..g.n{
        if g.cards[j].hit!=0{continue}
        for _ in 0..count(z.h,j){
            assert_eq!(lose_card(g,z,j),0);
            z.x[D]+=block
        }
    }
}
fn random_grit(g:&Game,s:State,k:usize,verify:bool)->(u64,Mass){
    let mut out=vec![];
    for (j,n) in items(s.h,verify){
        let mut y=s;
        assert_eq!(lose_card(g,&mut y,j),0);
        add(&mut y.r,k);fan(&mut y);merge(&mut out,y,n)
    }
    (size(s.h)as u64,out)
}
