// Conditional intent choices, unblocked hit counters, decaying plate,
// and one after-attack grant per living gardener per player turn.
const STALKER:u8=125;
const CLAM:u8=126;
const GARDEN:u8=127;
const LAST_SWING:usize=125;
const PLATED:usize=126;
const STARTLED:usize=127;
fn dock_damage(i:u8,m:u8,k:u8,j:usize)->(u8,u8){
    if i==STALKER{return [(14+k,1),(11+k,1),(4+k,2)][m as usize]}
    if i==CLAM{return if m==0{(11+k,1)}else{(0,0)}}
    let p=m+[2,0,1,3][j];
    let strength=3*(p/4);
    [(5+strength,1),(7+strength,1),(1+strength,3),(0,0)][(p%4)as usize]
}
fn dock_turn(i:u8,s:State,y:&mut [u8;KEYS])->u8{
    let m=s.x[PH];
    if i==STALKER{
        let (hit,n)=intent_damage(i,s,0);
        let unguarded=if hit==0{0}else{n.saturating_sub(s.x[D]/hit)};
        y[BOOST]+=3*unguarded;
        y[FRAIL]=u8::from(m==1);
        let options=if s.x[LAST_SWING]==m+1{7^(1<<m)}else{7};
        y[LAST_SWING]=m+1;return options
    }
    if i==CLAM{
        if m==1{y[BOOST]+=4}
        y[PH]=m^1;
        y[PLATED]=y[PLATED].saturating_sub(1);
        y[SHIELD]=y[PLATED].min(9)
    }else{
        y[PH]=m+1;
        y[STARTLED]=0
    }
    0
}
fn skittish(s:State,z:&mut State){
    for j in 0..4{
        let bit=1<<j;
        let index=loc(HP,j);
        if z.x[STARTLED]&bit==0&&z.x[index]>0&&z.x[index]<s.x[index]{
            z.x[loc(SHIELD,j)]+=7;
            z.x[STARTLED]|=bit
        }
    }
}
