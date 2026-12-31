// Evaluate a zero-mean conditional difference at each actual reveal.
// This program receives public alternatives only. No simulation sees any Q*.
struct Control {
    live: PairActor,
    val: PairActor,
    law: Rules,
    before: Map<Fight,f64>,
    bonus: Map<(Hand,u32),f64>,
}
impl Control {
    fn compute(&mut self,mut s:Hand,mut k:Choice,seed:u64)->[f64;4]{
        let mut held=[0.;4];
        let mut reveals=0;
        let mut crossed=false;
        for _ in 0..160{
            held[0]+=k.paid as f64;
            let mut draw=None;
            let mut u=uniform(seed,s.g.z+1,1+s.e);
            let turn=consume(8,self.law.a,s,k,|q,p|{u-=p;if u<0. && draw.is_none(){draw=Some(q)}});
            let (y,base)=if let Some(g)=turn{
                assert!(g.z<40);
                let list=self.law.deal(g.f,g.b);
                let before=*self.before.entry(g).or_insert_with(||{
                    let mut total=0.;
                    let mut x=0.;
                    for &(h,b,p)in list.iter(){total+=p;x+=p*self.val.pick(g.open(8,h,b)).quote}
                    assert!((total-1f64).abs()<1e-11);x
                });
                let mut x=uniform(seed,g.z+1,0);
                let &(h,b,_)=list.iter().find(|r|{x-=r.2;x<0.}).unwrap();
                (g.open(8,h,b),before)
            }else if let Some(q)=draw{
                let before=*self.bonus.entry((s,k.y.end_word(s))).or_insert_with(||{
                    let mut total=0.;let mut x=0.;
                    let t=consume(8,self.law.a,s,k,|z,p|{total+=p;x+=p*self.val.pick(z).quote});
                    assert!(t.is_none() && (total-1f64).abs()<1e-11);x
                });
                (q,before)
            }else{assert_eq!(k.y.left(s.g.hp),[0,0]);return held};
            let adj=self.val.pick(y).quote-base;
            if reveals==0{held[1]+=adj}
            if !crossed{held[2]+=adj}
            held[3]+=adj;
            reveals+=1;
            crossed|=turn.is_some();
            s=y;
            k=self.live.pick(s);
        }
        panic!("unresolved")
    }
}
fn main(){
    let args=std::env::args().skip(1).collect::<Vec<_>>();
    let a=args[0].parse().unwrap();
    let mut c=Control{live:PairActor::new(8,a,13,"D21"),val:PairActor::new(8,a,13,&args[1]),
        law:Rules::new(a),before:Map::default(),bonus:Map::default()};
    let mut out=io::stdout().lock();
    for line in io::stdin().lock().lines(){
        let t=line.unwrap();
        let mut row=t.split_whitespace();
        let seed:u64=row.next().unwrap().parse().unwrap();
        let s=pair_state(&row.by_ref().take(30).map(|x|x.parse().unwrap()).collect::<Vec<u8>>());
        let mut data=Vec::new();
        let best=c.live.pick(s);
        data.extend_from_slice(&(best.y.end_word(s)as f64).to_le_bytes());
        for item in row{
            let code=item.parse().unwrap();
            let k=opening(s,code);
            for i in 0..66{
                let r=c.compute(s,k,seed+4*i);
                for v in r{data.extend_from_slice(&v.to_le_bytes())}
            }
        }
        out.write_all(&data).unwrap();out.flush().unwrap();
    }
}
