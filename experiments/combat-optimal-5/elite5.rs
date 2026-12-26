// Elite-specific counters are visible or reconstructible from revealed plays.
// Unpowered damage uses the same HP cap but does not receive Slow.
const SHELL:usize=64;
const SLOW:usize=65;
const SHRIEK:usize=66;
const CHARGE:usize=67;
fn elite_intent(i:u8,s:State)->(u8,u8){
    let m=s.x[PH]as usize;let k=s.x[BOOST];
    match i{
        120=>if m<2{(0,0)}else{(15+k,1)},
        121=>[(19+k,1),(4+k,3)][m],
        122=>[(16+k,1),(16+k,1),(11+k,1),(8+k,2)][m],
        123=>[(18+s.x[CHARGE],1),(4,3),(0,0),(0,0)][m],
        _=>unreachable!()
    }
}
fn elite_turn(i:u8,x:&mut [u8;KEYS],m:u8){
    match i{
        120=>{
            if m==1{x[BOOST]=10}
            x[PH]=(m+1).min(2);x[SLOW]=0;
        },
        121=>{x[BOOST]+=1;x[PH]=1-m},
        122=>{
            x[PH]=(m+1)%4;
            if m==2{x[BOOST]+=4}
            x[SHELL]=21;
        },
        123=>{
            if m==0{x[CHARGE]=0}
            if m==1{x[CHARGE]=6}
            if m==3{x[PV]=99}
            x[PH]=[1,0,3,0][m as usize];
        },
        _=>unreachable!()
    }
}
