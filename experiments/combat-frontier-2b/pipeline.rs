// Independent estimator on a frozen, external set of complete legal promises.
// The evaluator receives no conditional prices or actual random tapes.
struct Continuation {
    a: PairActor,
    law: Rules,
    hands: Map<Hand, f64>,
    deals: Map<Fight, f64>,
}
fn opening(s:Hand,code:u32)->Choice {
    let mut all=Vec::new();
    gen(false,s.h,Point{rem:s.e,v:s.g.v,f:s.g.f,shield:s.q,..Point::default()},true,&mut all);
    let y=all.into_iter().find(|x|x.available(s.g.hp) && x.end_word(s)==code).unwrap();
    let left=y.left(s.g.hp);
    let paid=if y.extra>0{0}else{pays(left,enemy(8,s.g.z).hit,s.d+y.guard,false)as u8};
    Choice{y,quote:0.,paid}
}
impl Continuation {
    fn after(&mut self,s:Hand,k:Choice,estimate:bool)->f64 {
        let mut cost=k.paid as f64;
        let mut sum=0.;
        let next=consume(8,self.law.a,s,k,|h,p|{
            sum+=p;
            cost+=p*if estimate{self.a.pick(h).quote}else{self.actual(h)}
        });
        if let Some(g)=next {
            assert!(g.z<40);
            assert_eq!(sum,0.);
            if estimate{return cost+self.a.pre(g,self.a.detail)}
            if let Some(x)=self.deals.get(&g){return cost+x}
            let mut total=0.;
            for &(h,b,p)in self.law.deal(g.f,g.b).iter(){
                total+=p*self.actual(g.open(8,h,b));
                sum+=p;
            }
            cost+=total;
            self.deals.insert(g,total);
        }
        assert!((sum-1f64).abs()<1e-10 || (sum==0. && k.y.left(s.g.hp)==[0,0]));
        cost
    }
    fn actual(&mut self,s:Hand)->f64 {
        if let Some(x)=self.hands.get(&s){return *x}
        let k=self.a.pick(s);
        let v=self.after(s,k,false);
        self.hands.insert(s,v);
        v
    }
    fn sample(&mut self,mut s:Hand,mut k:Choice,seed:u64)->u32{
        let mut cost=0;
        for _ in 0..160 {
            cost+=k.paid as u32;
            let mut u=uniform(seed,s.g.z+1,1+s.e);
            let mut draw=None;
            if let Some(g)=consume(8,self.law.a,s,k,|q,p|{u-=p;if u<0. && draw.is_none(){draw=Some(q)}}){
                let mut x=uniform(seed,g.z+1,0);
                let &(h,b,_)=self.law.deal(g.f,g.b).iter().find(|r|{x-=r.2;x<0.}).unwrap();
                s=g.open(8,h,b);
            }else if let Some(q)=draw{s=q}
            else{assert_eq!(k.y.left(s.g.hp),[0,0]);return cost}
            k=self.a.pick(s);
        }
        panic!("open")
    }
}
fn pipeline(){
    let args=std::env::args().skip(1).collect::<Vec<_>>();
    let a=args[0].parse().unwrap();let arm=&args[1];
    let mut c=Continuation{a:PairActor::new(8,a,13,arm),law:Rules::new(a),hands:Map::default(),deals:Map::default()};
    for line in io::stdin().lock().lines(){
        let t=line.unwrap();
        let mut row=t.split_whitespace();
        let seed:u64=row.next().unwrap().parse().unwrap();
        let s=pair_state(&row.by_ref().take(30).map(|x|x.parse().unwrap()).collect::<Vec<u8>>());
        let best=c.a.pick(s);
        print!("{} {:.12}",best.y.end_word(s),best.quote);
        for item in row{
            let code=item.parse().unwrap();
            let k=opening(s,code);
            let q=c.after(s,k,true);
            let v=c.after(s,k,false);
            assert!(q>=best.quote-1e-8,"{} {} {} {}",code,best.y.end_word(s),q,best.quote);
            if code==best.y.end_word(s){assert!((q-best.quote).abs()<1e-8)}
            print!(" {} {} {:.12} {:.12}",code,k.paid,q,v);
            for i in 0..66 {print!(" {}",c.sample(s,k,seed+4*i))}
        }
        println!(" {} {} {}",c.hands.len(),c.deals.len(),c.a.decisions.len());
        io::stdout().flush().unwrap()
    }
}
