// Visible branches only. No draw or intent uses a generator while projecting.
#[derive(Debug)]
pub enum Request3{
    Draw(Vec<CardUid>),
    Weights(Vec<u64>,u64),
    Int(usize),
}
thread_local! {
    pub static SCRIPT3:std::cell::RefCell<Vec<usize>>=const{std::cell::RefCell::new(Vec::new())};
}
pub fn ask3(r:Request3)->usize{
    if let Some(j)=SCRIPT3.with(|x| x.borrow_mut().pop()){return j}
    std::panic::resume_unwind(Box::new(r))
}
// The game's MegaRandom.sample uses the high 53 bits, then scales in
// double, casts to f32 and walks the rounded weights with inclusive ties.
pub fn branch3(w:&[f32],total:f32)->usize{
    if total<=0. {return 0}
    let den=1u64<<53;
    let mut a=0;
    let mut counts=vec![0;w.len()];
    for j in 0..w.len(){
        let mut lo=a;let mut hi=den;
        while lo<hi{
            let m=(lo+hi)/2;
            let mut t=((m as f64 / den as f64)*total as f64)as f32;
            for z in &w[..=j]{t-=*z;}
            if t<=0.{lo=m+1}else{hi=m}
        }
        counts[j]=lo-a;a=lo;
    }
    let k=w.iter().rposition(|v|*v>0.).unwrap();
    counts[k]+=den-a;
    if let Some(j)=counts.iter().position(|&v|v==den){return j}
    ask3(Request3::Weights(counts,den))
}
