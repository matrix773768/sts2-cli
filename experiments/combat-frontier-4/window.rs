//! Two future pressure windows. Draw only once per public information set.
//! A second payment can be changed after its hand is observed. Its result
//! must be averaged BEFORE ranking choices in the first hand.
#[derive(Clone,Debug)]
pub struct Pool<T>{pub top:Vec<T>,pub unknown:Vec<T>,pub bottom:Vec<T>,pub discard:Vec<T>}
fn mix64(mut x:u64)->u64{
    x=x.wrapping_add(0x9e3779b97f4a7c15);
    x=(x^(x>>30)).wrapping_mul(0xbf58476d1ce4e5b9);
    x=(x^(x>>27)).wrapping_mul(0x94d049bb133111eb);
    x^(x>>31)
}
impl<T:Copy> Pool<T>{
    pub fn deal(&mut self,k:usize,mut column:u64)->Vec<T>{
        let mut hand=Vec::with_capacity(k);
        while hand.len()<k{
            if !self.top.is_empty(){hand.push(self.top.remove(0));continue}
            if self.unknown.is_empty(){
                if !self.bottom.is_empty(){hand.push(self.bottom.remove(0));continue}
                if self.discard.is_empty(){break}
                std::mem::swap(&mut self.unknown,&mut self.discard)
            }
            column=mix64(column);
            let j=(column%self.unknown.len() as u64)as usize;
            hand.push(self.unknown.remove(j));
        }
        hand
    }
    pub fn retire(&mut self,hand:&[T],out:u64){
        for (i,&x) in hand.iter().enumerate(){if out&(1<<i)==0{self.discard.push(x)}}
    }
}
#[derive(Default,Debug,Copy,Clone)]
pub struct Quote{pub loss:f64,pub fail:f64,pub uncovered:f64,pub payment:f64,pub stock:f64}
impl Quote{
    pub fn sample(&mut self,p:f64,l:f64,paid:f64,ok:bool,left:usize){
        self.loss+=p*l;self.payment+=p*paid;self.fail+=if ok{0.}else{p};self.stock+=p*left as f64;
    }
}
// Success means the scheduled pressure was either cancelled or fully paid
// by block. Infeasible protection admits a fallback with a positive payment.
pub fn answer<T>(menu:&[T],mut evaluate:impl FnMut(&T)->Quote)->(usize,Quote){
    let mut best=None;
    for (i,m) in menu.iter().enumerate(){
        let v=evaluate(m);
        assert!(v.loss.is_finite() && v.uncovered==0.);
        if best.is_none_or(|(_,old):(usize,Quote)|v.loss<old.loss-1e-10){best=Some((i,v))}
    }
    best.expect("no feasible bundle including the pass option")
}
pub fn settle(hp:i32,shield:i32,vuln:i32,hit:i32,future:i32)->(i32,i32){
    let raw=if vuln>0{hit*3/2}else{hit};
    ((hp-(raw-shield).max(0)).max(0),(vuln+future-1).max(0))
}
