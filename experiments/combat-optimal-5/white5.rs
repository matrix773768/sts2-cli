// Single generated colorless rider in the D0 templates. Upper-layer code
// decides when to drink each potion and when to skip.
const ENTRY:u8=103;
const FINESSE:u8=104;
const FLASH:u8=105;
const IMPATIENT:u8=106;
const MASTER:u8=107;
const MIND:u8=108;
const PRODUCE:u8=109;
const PROLONG:u8=110;
const PROWESS:u8=111;
const SCRAWL:u8=112;
const SHOCK:u8=113;
const LAST_GUARD:u8=114;
const LAST_STRIKE:u8=115;
const ETERNAL:u8=116;
const FISTS:u8=117;
fn shockwave(g:&Game,z:&mut State,n:u8) {
    for j in 0..4{
        if z.x[loc(HP,j)]==0{continue}
        for idx in [WEAK,VUL]{
            if matches!(g.enemy,0|18)&&z.x[GATE]>0{z.x[GATE]-=1}
            else{z.x[loc(idx,j)]+=n}
        }
    }
}
