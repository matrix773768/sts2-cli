#![allow(dead_code)]
include!(concat!(env!("FRONT_BUILD"), "/engine.rs"));
include!("plan.rs");
include!("fast.rs");

// Exact row denominators for up to two P/R triggers on a deck of at most 13.
// 360360 is divisible by every physical active-draw denominator. Resolve the
// publicly chosen word, reconstruct counts independently of f64 probabilities.
type Entry=(E,u8,Bag);
const LCM:u64=360360;
const UNIT:u128=10_000_000_000_000_000_000;
struct Row { den:u64, pay:u64, arcs:Vec<(usize,u64)> }
fn register(z:Entry,index:&mut Map<Entry,usize>,keys:&mut Vec<Entry>)->usize{
    if let Some(&j)=index.get(&z){return j}
    let j=keys.len();index.insert(z,j);keys.push(z);j
}
fn settle(policy:&mut Actor,s:State,w:u64,left:usize,paid:&mut u64,arcs:&mut BTreeMap<Entry,u64>){
    let y=policy.pick(s).a;
    if s.hp<=y.x{assert_eq!(y.pay,0);return}
    if y.extra{
        assert!(left>0 && y.pay==0);
        let a=policy.r.a;
        let h=delta(s.h,y.used);
        let mut b=s.b;
        if b==EMPTY{
            b=rest(a,y.post.f,h);
            b[if y.w%16==13{7}else{6}]-=1
        }
        let n=len(b);
        assert!(n>0 && n<=13 && w%n as u64==0);
        for k in 0..10{
            if b[k]==0{continue}
            let mut z=State{g:y.post,hp:s.hp-y.x,h,b,e:y.rem,d:y.block};
            z.h[k]+=1;z.b[k]-=1;
            settle(policy,z,w/n as u64*b[k]as u64,left-1,paid,arcs)
        }
    }else{
        *paid+=w*y.pay as u64;
        let (x,z)=y.post.branch();
        for g in [x,z.unwrap_or(x)]{*arcs.entry((g,s.hp-y.x,s.b)).or_default()+=w/2}
    }
}
fn closure(i:u8,a:u8,hps:&[u8],depth:u8,budget:u8,mode:&str){
    let mut actor=Actor::new(a,mode,budget);
    let mut keys=Vec::new();let mut ids=Map::default();
    let mut graph=Vec::new();
    for &hp in hps{register((initial(i),hp,op3::deck_(a)),&mut ids,&mut keys);}
    let mut max_due=0;
    while graph.len()<keys.len(){
        assert!(keys.len()<500000);
        let (g,hp,b)=keys[graph.len()];
        max_due=max_due.max(g.hit());
        let (den,hands)=op3::hands_(a,g.f,b);
        let scale=LCM*LCM*2;
        let mut records=BTreeMap::new();
        let mut pay=0;let mut total=0;
        for (h,b,w) in hands{
            total+=w;
            settle(&mut actor,State{h,b,g,hp,e:3,d:0},w as u64*scale,2,&mut pay,&mut records)
        }
        assert_eq!(den,total);
        let den=den as u64*scale;
        let arcs=records.into_iter().map(|(y,w)|(register(y,&mut ids,&mut keys),w)).collect::<Vec<_>>();
        assert!(arcs.iter().map(|r|r.1).sum::<u64>()<=den);
        graph.push(Row{den,pay,arcs})
    }
    let n=graph.len();
    let mut hold=vec![UNIT;n];
    let mut k=0;
    let q=loop{
        k+=1;assert!(k<101);
        hold=graph.iter().enumerate().map(|(j,row)|{
            let x=row.arcs.iter().filter(|&&(t,_)|keys[t].1==keys[j].1)
                .map(|&(t,w)|hold[t]*w as u128).sum::<u128>();
            x.div_ceil(row.den as u128)
        }).collect();
        let m=*hold.iter().max().unwrap();
        if m<UNIT{break m}
    };
    let mut prices=vec![(0u128,0u128,UNIT);n];
    for _ in 0..depth {
        prices=graph.iter().map(|r|{
            let mut lo=r.pay as u128*UNIT;let mut hi=lo;let mut resid=0;
            for &(j,w)in &r.arcs{
                let (x,y,p)=prices[j];
                let z=w as u128;
                lo+=x*z;hi+=y*z;resid+=p*z
            }
            let d=r.den as u128;(lo/d,hi.div_ceil(d),resid.div_ceil(d))
        }).collect();
    }
    for (j,&hp)in hps.iter().enumerate(){
        let (lo,hi,m)=prices[j];
        let tail=(hp as u128*max_due as u128*k*UNIT).div_ceil(UNIT-q);
        let upper=hi+tail*m;
        println!("BOUND,{mode},{hp},{budget},{n},{max_due},{k},{q},{lo},{hi},{m},{tail},{upper}")
    }
}
fn main(){
    let args=std::env::args().skip(1).collect::<Vec<_>>();
    let i=args[1].parse().unwrap();let a=args[2].parse().unwrap();
    let hps:Vec<u8>=args[3].split(',').map(|v|v.parse().unwrap()).collect();
    let d=args[4].parse().unwrap();let end=args[5].parse().unwrap();
    for name in args[7].split(','){closure(i,a,&hps,d,end,name)}
}
