// Counters are public and indexed in engine/{forced,items,effects,position}.rs.
// A local horizon, not a simulator, learning target or admissible bound.
fn durable2(x:&[u8],hp:i64,live:i64,tempo:i64,style:usize)->i64{
    // Estimated HP saved by a durable power per 25 effective enemy HP,
    // capped at six turns. Conditional effects have smaller coefficients.
    let thorns=(x[31] as i64+x[144] as i64).min(10);
    let dex=x[32].saturating_sub(x[33]) as i64;
    let ritual=x[34].min(3) as i64;
    let inferno=x[50].min(18) as i64;
    let stamps=if x[76]>0{1+x[339].min(2) as i64}else{0};
    let duration=(hp*1000*6/(25*tempo.max(4))).clamp(0,6000);
    let trickle=thorns*440+dex*650+ritual*1190
               +inferno*(86+34*live.min(3))+stamps*2240;
    let bonus=duration*trickle/1000;
    if style==8{bonus*3/2}else{bonus}
}
