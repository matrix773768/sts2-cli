#![allow(dead_code)]
include!(concat!(env!("FRONT_BUILD"), "/engine.rs"));
include!("plan.rs");
include!("fast.rs");

// Cold actor, cold rule tables. Every world runs all methods in both orders.
// Include action binding to the already public state and instrument teardown.
fn main(){
    let args=std::env::args().skip(1).collect::<Vec<_>>();
    let i=args[1].parse().unwrap();let a=args[2].parse().unwrap();
    let hps:Vec<u8>=args[3].split(',').map(|v|v.parse().unwrap()).collect();
    let n=args[6].parse::<usize>().unwrap();
    let arms=args[7].split(',').map(|v|{
        let (arm,k)=v.split_once('@').unwrap();(arm,k.parse::<u8>().unwrap())
    }).collect::<Vec<_>>();
    for j in 0..n{
        for &hp in &hps {
            let seed=73000+j as u64;
            let mut order=arms.clone();
            order.rotate_left(j%arms.len());
            let mut checks=Map::default();
            for rev in 0..2{
                if rev==1 {order.reverse()}
                for (pos,&(arm,h))in order.iter().enumerate(){
                    let c=cpu();
                    let now=Instant::now();
                    let mut r=Rules::new(a);
                    let mut actor=Actor::new(a,arm,h);
                    let setup=now.elapsed().as_nanos();
                    let run=roll(&mut actor,&mut r,i,hp,seed,-1,3);
                    let count=actor.decisions;let words=actor.quotes;
                    assert_eq!(actor.trials+actor.exact.calls,0);
                    let elapsed=now.elapsed().as_nanos();
                    drop(actor);drop(r);
                    let total=now.elapsed().as_nanos();
                    let cycles=cpu()-c;
                    let proof=(run.first,run.loss,run.turns,run.steps,count,words);
                    if rev==0{checks.insert((arm,h),proof);}else{assert_eq!(checks[&(arm,h)],proof)}
                    println!("TIME,{hp},{seed},{rev},{pos},{arm},{h},{setup},{},{},{},{elapsed},{total},{cycles},{count},{words},{},{},{},{}",
                        run.initial,run.spent,setup+run.spent,run.first,run.loss,run.turns,run.steps)
                }
            }
        }
    }
}
