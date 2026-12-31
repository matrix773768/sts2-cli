#![allow(dead_code)]
include!(concat!(env!("FRONT_BUILD"), "/engine.rs"));
include!("plan.rs");
include!("fast.rs");
use std::io::Write;
fn ask(i:u8,a:u8,end:u8,names:&[&str],detail:u8) {
    let mut actors=names.iter().map(|s|Actor::new(a,s,end)).collect::<Vec<_>>();
    for line in io::stdin().lock().lines() {
        let (s,_)=observation(i,&format!("{} 0",line.unwrap()));
        let mut reply=vec![];
        for policy in &mut actors {
            let (z,bids)=policy.decide(s);
            let y=z.a;
            let mut txt=format!("{}:{}:{}:{}:{:.12}",path(y.w),y.pay,y.x,y.extra as u8,z.q);
            if detail>0 {txt+=&format!(":{}",bids.iter().map(|v|format!("{}={:.12}",path(v.a.w),v.q)).collect::<Vec<_>>().join("."))}
            if detail>1 {txt+=&format!(":{}",all(s,false).iter().map(|v|format!("{}-{}-{}",path(v.w),v.pay,v.x)).collect::<Vec<_>>().join("."))}
            reply.push(txt)
        }
        println!("{}",reply.join(" "));io::stdout().flush().unwrap()
    }
}
// Forward flow. Collapse public states only after the full segment and its chance law.
fn flow(actor:&mut Actor,i:u8,hp:u8,depth:u8,level:u8)->Total {
    let mut scorer=Rules::new(actor.r.a);
    let mut t=Total::default();
    let mut waiting=BTreeMap::from([((initial(i),hp,op3::deck_(actor.r.a)),1.)]);
    for j in 1..=depth {
        if waiting.is_empty(){break}
        let mut seen=BTreeMap::new();
        for ((g,hp,b),p) in std::mem::take(&mut waiting) {
            for &(h,b,w) in scorer.deal(g.f,b).iter(){
                freeze(&mut seen,State{g,hp,h,b,e:3,d:0},p*w)
            }
        }
        for energy in (0..=3).rev(){
            let mut extra_states=BTreeMap::new();
            for (s,p)in seen {
                assert!(s.e<=energy);
                if s.e<energy{freeze(&mut extra_states,s,p);continue}
                let z=actor.pick(s);
                let y=z.a;
                t.n+=1;t.reach+=p;t.loss+=p*y.pay as f64;
                if level>=2 || level==1 && j==1 && s.e==3 {
                    println!("STEP,{},{hp},{j},{},{:.16e},{},{},{},{:.12}",actor.mode,fmt(s),p,path(y.w),y.x,y.pay,z.q)
                }
                if y.x>=s.hp{t.mean+=p*j as f64;for k in j as usize..=8{t.cdf[k-1]+=p}}
                else if y.extra {extra(scorer.a,s,y,|x,w|freeze(&mut extra_states,x,p*w))}
                else{eachpost(y.post,|g,w|*waiting.entry((g,s.hp-y.x,s.b)).or_default()+=p*w)}
            }
            seen=extra_states;
        }
        assert!(seen.is_empty());
    }
    t.mass=waiting.values().sum();t
}
fn run_flow(i:u8,a:u8,hps:&[u8],d:u8,end:u8,level:u8,names:&[&str]){
    for name in names{
        let mut policy=Actor::new(a,name,end);
        for &hp in hps{
            let start=Instant::now();let c=cpu();
            let o=flow(&mut policy,i,hp,d,level);
            let work=policy.planner.as_ref().map(|p|p.work).unwrap_or([0;6]);
            println!("FLOW,{name},{hp},{:.14},{:.14e},{:.10},{:.10},{},{},{},{}",o.loss,o.mass,o.mean,o.reach,o.n,start.elapsed().as_micros(),cpu()-c,work.map(|i|i.to_string()).join(","));
        }
    }
}
fn main(){
    let args=std::env::args().skip(1).collect::<Vec<_>>();
    let i=args[1].parse().unwrap();let a=args[2].parse().unwrap();
    let hps:Vec<u8>=args[3].split(',').map(|v|v.parse().unwrap()).collect();
    let d=args[4].parse().unwrap();let end=args[5].parse().unwrap();let level=args[6].parse().unwrap();
    let names:Vec<_>=args[7].split(',').collect();
    match args[0].as_str(){
        "flow"=>run_flow(i,a,&hps,d,end,level,&names),
        "ask"=>ask(i,a,end,&names,level),
        _=>legacy()
    }
}
