//! Public decisions only. The caller enumerates alternative payments and the
//! legal observation law AFTER each commitment. A reused price must include
//! the conditional inventory, conversion and all remaining depth resources.
#[derive(Clone,Copy,Debug)]
pub struct Bid<A> {
    pub act:A, pub paid:f64, pub total:f64,
}
pub trait Supply: Sized {
    type State;
    type Act:Copy;
    type Menu:std::ops::Deref<Target=Vec<Self::Act>>;
    fn menu(&mut self,s:&Self::State)->Self::Menu;
    fn permitted(&self,_:&Self::State,_:Self::Act)->bool{true}
    fn continuation(&mut self,_:&Self::State)->Option<f64>{None}
    fn remember(&mut self,_:&Self::State,_:&Bid<Self::Act>){}
    fn trace(&mut self,_:&Self::State,_:&Bid<Self::Act>){}
    fn prefer(&self,s:&Self::State,x:&Bid<Self::Act>,y:&Bid<Self::Act>)->bool;
    fn observations(&mut self,s:&Self::State,a:Self::Act,
        offer:impl FnMut(&mut Self,f64,f64,Option<&Self::State>));
    fn stop(&self,_:&Self::State,_:&Bid<Self::Act>)->bool{false}
}
pub fn value<M:Supply>(m:&mut M,s:&M::State)->f64{
    if let Some(c)=m.continuation(s){return c}
    let b=allocate(m,s); m.remember(s,&b); b.total
}
pub fn price<M:Supply>(m:&mut M,s:&M::State,a:M::Act)->Bid<M::Act>{
    let mut total=0.;let mut paid=0.;let mut mass=0.;
    m.observations(s,a,|solver,p,c,next|{
        let rest=if let Some(ns)=next{value(solver,ns)}else{0.};
        assert!(p>0.);
        mass+=p;paid+=p*c;total+=p*(c+rest);
    });
    assert!((mass-1.).abs()<1e-8 && total.is_finite());
    Bid{act:a,paid,total}
}
pub fn allocate<M:Supply>(m:&mut M,s:&M::State)->Bid<M::Act>{
    let options=m.menu(s); let mut best=None;
    for &a in options.iter(){
        if !m.permitted(s,a){continue}
        let q=price(m,s,a);
        m.trace(s,&q);
        if best.as_ref().is_none_or(|b|m.prefer(s,&q,b)){
            best=Some(q);
            if m.stop(s,&q){break}
        }
    }
    best.expect("no supported commitment")
}
