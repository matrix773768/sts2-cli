#![allow(dead_code)]
include!(concat!(env!("FRONT_BUILD"), "/engine.rs"));
include!("plan.rs");
include!("fast.rs");

// Bellman residual for a policy switch. All post-switch observations are
// re-optimized by the destination actor, never by an optimal-policy oracle.
#[derive(Copy,Clone,Default)]
struct Value { loss:f64, residual:f64 }
impl Value{
    fn add(&mut self,p:f64,y:Value){self.loss+=p*y.loss;self.residual+=p*y.residual}
}
struct Ledger {
    law:Rules,
    after:Actor,
    prices: Map<(u8,E,u8,Bag),Value>,
}
impl Ledger{
    fn price(&mut self,d:u8,g:E,hp:u8,b:Bag)->Value{
        if d==0{return Value{loss:0.,residual:1.}}
        let k=(d,g,hp,b);
        if let Some(&r)=self.prices.get(&k){return r}
        let mut v=Value::default();
        for &(h,b,p) in self.law.deal(g.f,b).iter(){
            let s=State{g,hp,h,b,e:3,d:0};
            let y=self.after.pick(s).a;
            v.add(p,self.q(d,s,y))
        }
        self.prices.insert(k,v);v
    }
    fn q(&mut self,d:u8,s:State,y:Act)->Value{
        let mut v=Value{loss:y.pay as f64,residual:0.};
        if y.x<s.hp{
            if y.extra{extra(self.law.a,s,y,|z,p|{
                let u=self.after.pick(z).a;
                v.add(p,self.q(d,z,u))
            })}
            else{eachpost(y.post,|g,p|v.add(p,self.price(d-1,g,s.hp-y.x,s.b)))}
        }
        v
    }
}
#[derive(Default)]
struct Sum{
    mass:f64,positive:f64,negative:f64,good:f64,bad:f64,closed:f64,late:f64,
    n:u64,
}
impl Sum{
    fn add(&mut self,p:f64,x:Value,y:Value){
        let gain=x.loss-y.loss;
        self.n+=1;self.mass+=p;
        self.positive+=p*gain.max(0.);
        self.negative+=p*(-gain).max(0.);
        if gain>1e-10{self.good+=p}
        else if gain< -1e-10{self.bad+=p}
        self.closed+=p*x.residual;
        self.late+=p*y.residual
    }
    fn show(&self)->String{
        format!("{},{:.16e},{:.16e},{:.16e},{:.16e},{:.16e},{:.16e},{:.16e}",self.n,self.mass,self.positive,self.negative,self.good,self.bad,self.closed,self.late)
    }
}
#[derive(Clone,Copy)]
struct Mark{
    s:State,p:f64,u:Bid,v:Bid,dx:Value,dy:Value,t:u8
}
impl Mark{
    fn gap(&self)->f64{self.dx.loss-self.dy.loss}
    fn line(&self)->String{
        format!("{},{},{:.16e},{},{},{},{},{:.12},{:.12},{:.12},{},{},{},{},{:.12},{:.12},{:.12},{:.14e},{:.14e},{:.14e},{:.14e}",
            fmt(self.s),self.t,self.p,path(self.u.a.w),self.u.a.extra as u8,self.u.a.x,self.u.a.pay,self.u.q,self.dx.loss,self.dx.loss-self.u.a.pay as f64,
            path(self.v.a.w),self.v.a.extra as u8,self.v.a.x,self.v.a.pay,self.v.q,self.dy.loss,self.dy.loss-self.v.a.pay as f64,
            self.gap(),self.gap()*self.p,self.dx.residual,self.dy.residual)
    }
}
fn bridge(a:u8,i:u8,hp:u8,d:u8,src:&mut Actor,dst:&mut Ledger){
    let names=format!("{},{},{},{},{}",src.mode,src.end,dst.after.mode,dst.after.end,hp);
    let root=(initial(i),hp,op3::deck_(a));
    let val=dst.price(d,root.0,hp,root.2);
    let mut waiting=BTreeMap::from([(root,1.)]);
    let mut totals:BTreeMap<(u8,u8),Sum>=BTreeMap::new();
    let mut top=BTreeMap::<(u8,bool,bool),Vec<(f64,Mark)>>::new();
    let mut from=0.;let mut gain=0.;let mut turns=0.;let mut reach=0.;
    for t in 1..=d{
        if waiting.is_empty(){break}
        let mut seen=BTreeMap::new();
        for ((g,hp,b),p)in std::mem::take(&mut waiting){
            turns+=p;
            for &(h,b,w)in dst.law.deal(g.f,b).iter(){freeze(&mut seen,State{g,hp,h,b,e:3,d:0},p*w)}
        }
        for e in (0..=3).rev(){
            let mut extra_states=BTreeMap::new();
            for (s,p) in seen{
                if s.e<e{freeze(&mut extra_states,s,p);continue}
                assert_eq!(s.e,e);
                reach+=p;
                let u=src.pick(s);
                let y=u.a;
                let v=dst.after.pick(s);
                let z=v.a;
                if y.w!=z.w {
                    let dx=dst.q(d+1-t,s,y);
                    let dy=dst.q(d+1-t,s,z);
                    let r=Mark{s,p,u,v,dx,dy,t};
                    let gap=r.gap();
                    let class=if y.extra||z.extra{0}
                        else if y.x>z.x && y.pay>z.pay{1}
                        else if y.x<z.x && y.pay<z.pay{2}
                        else{3};
                    let segment=if t==1&&e==3{0}else if e==3{1}else{2};
                    totals.entry((class,segment)).or_default().add(p,dx,dy);
                    gain+=p*gap;
                    if gap.abs()>1e-10 {
                        for weight in [true,false]{
                            let score=gap.abs()*if weight{p}else{1.};
                            let group=top.entry((class,gap>0.,weight)).or_default();
                            if group.len()<5 || score>group.last().unwrap().0{
                                group.push((score,r));
                                group.sort_by(|x,y|y.0.total_cmp(&x.0));
                                group.truncate(5)
                            }
                        }
                    }
                }
                from+=p*y.pay as f64;
                if y.x<s.hp{
                    if y.extra{extra(a,s,y,|x,w|freeze(&mut extra_states,x,p*w))}
                    else{eachpost(y.post,|g,w|*waiting.entry((g,s.hp-y.x,s.b)).or_default()+=p*w)}
                }
            }
            seen=extra_states
        }
        assert!(seen.is_empty());
    }
    let tail=waiting.values().sum::<f64>();
    assert!((from-val.loss-gain).abs()<2e-8);
    println!("CHANGE,{names},{from:.14},{:.14},{gain:.14},{turns:.12},{reach:.12},{tail:.12e},{:.12e}",val.loss,val.residual);
    for ((class,segment),x)in totals{println!("PART,{names},{class},{segment},{}",x.show())}
    for ((class,positive,weighted),group)in top{
        for (j,(_,r))in group.into_iter().enumerate(){
            println!("SWAP,{names},{class},{positive},{weighted},{j},{}",r.line())
        }
    }
}
fn main(){
    let args=std::env::args().skip(1).collect::<Vec<_>>();
    let i=args[1].parse().unwrap();let a=args[2].parse().unwrap();
    let hps:Vec<u8>=args[3].split(',').map(|v|v.parse().unwrap()).collect();
    let d=args[4].parse().unwrap();
    let mut names=args[7].split(',').map(|m|{
        let (mode,h)=m.split_once('@').unwrap();Actor::new(a,mode,h.parse().unwrap())
    });
    let mut dst=Ledger{law:Rules::new(a),after:names.next().unwrap(),prices:Map::default()};
    for mut src in names{
        for &hp in &hps{bridge(a,i,hp,d,&mut src,&mut dst)}
    }
}
