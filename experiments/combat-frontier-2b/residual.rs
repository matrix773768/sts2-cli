// At a new-hand observation, replace yesterday's cost for the next hand
// by its exact expectation over the re-planned public hands. Sum differences
// along the D21 trajectory. No actual hidden draw or stored solution is read.
#[derive(Clone,Copy,Default)]
struct More{kind:u8,n:usize,width:usize,gap:f64,seed:u64}
fn settings(tag:&str)->More{
    if tag=="D21"{return More::default()}
    let t:Vec<_>=tag.split('_').collect();
    let kind=t[0].as_bytes()[0];
    assert!(matches!(kind,b'V'|b'R'|b'H'|b'Z'));
    More{kind,n:t[1].parse().unwrap(),width:t[2].parse().unwrap(),
        gap:t[3].parse::<f64>().unwrap()/10.,seed:t[4].parse::<u64>().unwrap()}
}
impl PairActor{
    fn change(&mut self,g:Fight)->f64{
        if let Some(x)=self.swings.get(&g){return *x}
        let base=self.pre(g,self.detail);
        let mut exp=0.;let mut mass=0.;
        for &(h,b,p)in self.rules.deal(g.f,g.b).iter(){
            exp+=p*self.pick(g.open(self.i,h,b)).quote;
            mass+=p;
        }
        assert!((mass-1f64).abs()<1.0e-11);
        let dx=exp-base;
        self.swings.insert(g,dx);
        dx
    }
    fn one(&mut self,s:Hand,k:Choice)->f64{
        let mut a=0.;
        if let Some(g)=consume(self.i,self.rules.a,s,k,|y,p|{
            let c=self.pick(y);a+=p*self.one(y,c)
        }){self.change(g)}
        else{a}
    }
    fn route(&mut self,mut s:Hand,mut k:Choice,seed:u64,kind:u8)->f64{
        let mut raw=0.;let mut value=k.quote;
        for _ in 0..160{
            self.moves+=1;
            raw+=k.paid as f64;
            let mut coin=uniform(seed,s.g.z+1,1+s.e);
            let mut card=None;
            if let Some(g)=consume(self.i,self.rules.a,s,k,|r,p|{
                coin-=p;if coin<0.&&card.is_none(){card=Some(r)}
            }){
                assert!(g.z<40);
                if kind!=b'R'{value+=self.change(g)}
                let mut u=uniform(seed,g.z+1,0);
                let &(h,b,_)=self.rules.deal(g.f,g.b).iter().find(|v|{u-=v.2;u<0.}).unwrap();
                s=g.open(self.i,h,b)
            }else if let Some(y)=card{s=y}
            else{
                assert_eq!(k.y.left(s.g.hp),[0,0]);
                return if kind==b'R'{raw}else{value}
            }
            k=self.pick(s);
        }
        panic!("unfinished")
    }
    fn prepare(&mut self,s:Hand,top:Choice,opt:More)->Vec<Choice>{
        let mut menu=vec![];
        for &y in self.menus.options(s,true).iter(){
            if !y.available(s.g.hp){continue}
            let mut k=Choice{y,..Choice::default()};
            let left=y.left(s.g.hp);
            assert_ne!(left,[0,0]);
            if y.extra>0{
                extra_duo(self.rules.a,s,y,|q,p|k.quote+=self.pick(q).quote*p);
            }else{
                let now=pays(left,enemy(self.i,s.g.z).hit,s.d+y.guard,false);
                if now>top.quote+opt.gap{continue}
                k.paid=now as u8;
                k.quote=now+self.pre(y.next(s),self.detail);
            }
            if k.quote<=top.quote+opt.gap{menu.push(k)}
        }
        menu.sort_by(|x,y|if better(x,y,s){std::cmp::Ordering::Less}
            else if better(y,x,s){std::cmp::Ordering::Greater}else{std::cmp::Ordering::Equal});
        assert_eq!(menu[0].y.end_word(s),top.y.end_word(s));
        let mut used=Vec::new();
        let mut selected=vec![];
        for k in menu{
            // Group only identical complete public successor laws with identical payments.
            let mut deal=vec![];
            let f=consume(self.i,self.rules.a,s,k,|h,p|deal.push((h,p.to_bits())));
            let id=(f,k.paid,deal);
            if used.contains(&id){continue}
            used.push(id);selected.push(k);
            if selected.len()==opt.width{break}
        }
        selected
    }
    fn online(&mut self,s:Hand)->Choice{
        let top=self.pick(s);
        let opt=self.more;
        if opt.kind==0||top.y.left(s.g.hp)==[0,0]{return top}
        if let Some(&v)=self.revised.get(&s){return v}
        let plans=self.prepare(s,top,opt);
        if plans.len()==1{return top}
        self.sites+=1;self.paths+=plans.len();
        let mut v=top;let mut cost=f64::INFINITY;
        let public=pair_text(s).bytes().fold(opt.seed+1,|v,c|v.wrapping_mul(1099511628211)^(c as u64));
        let key=(1u64<<52)+((public&((1<<41)-1))<<10);
        for k in plans{
            let x=match opt.kind{
                b'H'=>k.quote+self.one(s,k),
                b'Z'=>k.quote,
                _=>(0..opt.n).map(|m|self.route(s,k,key+4*m as u64,opt.kind)).sum::<f64>()/opt.n as f64
            };
            if x+1.0e-8<cost{v=k;cost=x}
        }
        if v.y.end_word(s)!=top.y.end_word(s){self.changed+=1}
        v.quote=cost;
        self.revised.insert(s,v);
        v
    }
}
