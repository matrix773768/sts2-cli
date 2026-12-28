"""D1 verification only. No new switch in the player or scoring rules."""
from build1 import replace as patch
def host(v):
    k='        if cfg.flags&512!=0{'
    return patch(v,k,'''        if cfg.flags&1024!=0 {
            use std::fmt::Write as _;
            assert!(cmd=="vine" && s.x[377]==195 && n==0 && cfg.por==3 && cfg.leaf==3);
            let n:usize=num(x);let p=(0..n).map(|_|num(x)).collect::<Vec<u8>>();
            let (m,fee)=advance(g,s,&p,true);
            let arity=stoke_size(&m).unwrap();let den=generation_mass(&m).unwrap();
            let a:u64=num(x);let b:u64=num(x);
            assert!(a<b && b<=den && b-a<=200_000);
            let mut packed=String::new();
            for k in a..b{
                let y=reveal_generation(g,m,k).unwrap();
                let opts=blend(&mut q.data.p,y,cfg.por,&mut q.por).expect("reachable menu");
                let value=opts.iter().copied().map(|f|q.bill(f)).fold(f64::INFINITY,f64::min);
                let price=value as u32;
                assert!(value==price as f64);
                write!(&mut packed,"{price:08x}").unwrap()
            }
            println!("XS {arity} {den} {fee} {} {} {packed}",q.por.edges,q.data.stats.net_calls);
            return
        }
'''+k)
