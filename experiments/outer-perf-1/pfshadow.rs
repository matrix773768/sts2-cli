// Profiling copy only. Caches never return state, policy, expansion order or an RNG value.
use super::{View,PlayCard};
use std::{cell::RefCell,collections::{BTreeMap,VecDeque},time::Instant,hash::{Hash,Hasher},collections::hash_map::DefaultHasher};
use spire_engine::{environment::Environment as Env,entity_network::prepare::Packed,cross_zone::graph::Graph};
type Totals=BTreeMap<&'static str,u64>;
struct Hit { key:u64, x:Packed,g:Graph,y:Vec<f32>,last:usize,size:usize }
struct State { w:Env,action:usize,menu:String,remaining:usize,step:usize }
struct Two { a:String,b:String,w:Env,path:Vec<usize> }
#[derive(Default)]
struct Panel {
    token:Option<(usize,u32)>, root:usize, cache:VecDeque<Hit>, allocated:usize,
    states:Vec<State>, pairs:Vec<Two>, totals:Totals, mode:u8, active:bool, e:Vec<serde_json::Value>
}
thread_local!{static P:RefCell<Panel>=RefCell::new(Panel::default());}
fn add(t:&mut Totals,k:&'static str,n:u64){*t.entry(k).or_default()+=n}
fn ns(t:Instant)->u64{t.elapsed().as_nanos()as u64}
pub fn begin(on:bool){
    let mode=match std::env::var("PF_MODE").as_deref(){Ok("skip")=>2,Ok("observe")=>1,_=>0};
    P.with_borrow_mut(|p|*p=Panel{mode,active:on,..Panel::default()});
}
pub fn start(fight:usize,round:u32,step:usize){
    P.with_borrow_mut(|p|{
        if !p.active{return}
        let k=Some((fight,round));
        if p.token!=k {
            p.token=k;p.cache.clear();p.allocated=0;p.states.clear();
            add(&mut p.totals,"reset",1);
        }
        p.root=step;p.pairs.clear();add(&mut p.totals,"roots",1);
    })
}
pub fn logits(x:&Packed,g:&Graph,f:impl FnOnce()->Vec<f32>)->Vec<f32>{
    P.with_borrow_mut(|p|{
        if !p.active || p.mode==0 {return f()}
        let st=Instant::now();let mut hasher=DefaultHasher::new();x.ids.hash(&mut hasher);x.actions.hash(&mut hasher);
        let key=hasher.finish();let t=&mut p.totals;
        let hit=p.cache.iter_mut().rev().find(|e|e.key==key && e.g==*g && e.x==*x &&
            e.x.weights.iter().map(|v|v.to_bits()).eq(x.weights.iter().map(|v|v.to_bits())));
        add(t,"calls",1);
        if let Some(e)=hit{
            let y=e.y.clone();let same=e.last==p.root;e.last=p.root;
            add(t,if same{"same"}else{"cross"},1);
            add(t,"memo_ns",ns(st));
            if p.mode==2 {add(t,"skip",1);return y}
            let w=Instant::now();let actual=f();let n=ns(w);
            add(t,"hit_ns",n);add(t,if same{"same_ns"}else{"cross_ns"},n);
            assert!(actual.iter().map(|x|x.to_bits()).eq(y.iter().map(|x|x.to_bits())));
            add(t,"bits",actual.len()as u64);
            return actual;
        }
        add(t,"memo_ns",ns(st));let w=Instant::now();let y=f();add(t,"miss_ns",ns(w));
        let st=Instant::now();let size=x.bytes()+g.kinds.len()*2+g.send.len()*12+g.recv.len()*8+y.len()*4;
        if size<=786432 {
            while p.allocated+size>786432 || p.cache.len()>=128 {p.allocated-=p.cache.pop_front().unwrap().size;}
            p.allocated+=size;p.cache.push_back(Hit{key,x:x.clone(),g:g.clone(),y:y.clone(),last:p.root,size});
        }
        add(t,"memo_ns",ns(st));y
    })
}
pub fn visit(w:&Env,v:View,next:usize,remaining:usize)->Option<String>{
    P.with_borrow_mut(|p|{
        if !p.active || p.mode!=1{return None}
        let st=Instant::now();let mut state=false;let mut same=false;let mut cross=false;let mut cross_step=false;
        let mut strict=false;let mut relaxed=false;let mut budget=false;
        let menu=format!("{:?}/{:?}",v.menu,v.masked);
        for a in &p.states {
            if a.menu!=menu{continue}
            if a.w.perf_equal(w) {
                if a.step==p.root{state=true;same|=a.action==next}
                else{cross=true;cross_step|=a.action==next;budget|=a.action==next && a.remaining==remaining;}
                strict|=a.action==next && a.w.perf_strict(w);
            }else if a.action==next && !relaxed {relaxed=a.w.perf_relaxed(w);}
        }
        p.states.push(State{w:w.clone(),action:next,menu,remaining,step:p.root});
        let t=&mut p.totals;
        for (name,yes) in [("visited",true),("same_state",state),("cross_state",cross),("same_action",same),
            ("cross_action",cross_step),("union_action",same||cross_step),("cross_budget",budget),("strict",strict),
            ("discard_extra",relaxed&&!same&&!cross_step)] {add(t,name,yes as u64)}
        let id=match v.menu[next]{
            PlayCard{hand_idx,target}=>Some(format!("{}@{:?}",w.perf_action(hand_idx),target)),_=>None
        };
        add(t,"probe_ns",ns(st));id
    })
}
pub fn after(w:&Env,actions:&[usize],id:Option<String>){
    P.with_borrow_mut(|p|{
        if !p.active || p.mode!=1 || actions.len()>2{return}
        let Some(id)=id else{return};let st=Instant::now();
        if actions.len()==1{p.pairs.push(Two{a:id,b:String::new(),w:w.clone(),path:actions.to_vec()});}
        else if let Some(first)=p.pairs.iter().find(|v|v.path==actions[..1]) {
            let a=first.a.clone();let t=&mut p.totals;
            add(t,"two",1);
            if a!=id {
                if let Some(old)=p.pairs.iter().find(|v|v.a==id && v.b==a){
                    add(t,"reverse",1);
                    add(t,"rng_equal",old.w.perf_rng(w)as u64);
                    add(t,"successor",old.w.perf_equal(w)as u64);
                    add(t,"relaxed",old.w.perf_relaxed(w)as u64);
                    add(t,"strict_pair",old.w.perf_strict(w)as u64);
                }
                p.pairs.push(Two{a,b:id,w:w.clone(),path:actions.to_vec()});
            }
        }
        add(&mut p.totals,"pairs_ns",ns(st));
    })
}
pub fn record(){
    P.with_borrow_mut(|p|if p.active{
        p.e.push(serde_json::json!([p.root,std::mem::take(&mut p.totals)]));
    });
}
pub fn queue(n:u64,follow:bool){
    P.with_borrow_mut(|p|if p.active{
        add(&mut p.totals,"queued",1);add(&mut p.totals,"follow",follow as u64);
        add(&mut p.totals,"follow_ns",if follow{n}else{0});
    })
}
pub fn flush(){
    P.with_borrow_mut(|p|if p.active{
        let root=std::path::PathBuf::from(std::env::var_os("PF_OUT").unwrap());
        let f=root.join(format!("{}-{}.json",std::process::id(),std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).unwrap().as_nanos()));
        std::fs::write(f,serde_json::to_vec(&(&p.e,&p.totals)).unwrap()).unwrap();
        *p=Panel::default();
    });
}
