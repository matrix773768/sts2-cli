#[derive(Default,Debug,Clone,Copy)]
struct Choice{
    y:Point,quote:f64,paid:u8,
}
fn better(x:&Choice,y:&Choice,s:Hand)->bool{
    let rank=|p:&Choice|{
        let z=p.y.left(s.g.hp);
        ((p.quote*1e9).round()as i64,u8::from(z!=[0,0]),z[0]+z[1],p.paid,p.y.end_word(s))
    };
    rank(x)<rank(y)
}
#[derive(Default)]
struct PairActor{
    i:u8,end:u8,
    arm:String,flat:bool,
    detail:u8,draws:u8,
    menus:Alloc,rules:Rules,
    far:Warehouse,
    memo:Map<(Fight,u8),f64>,
    decisions:Map<Hand,Choice>,
    calls:u64,quotes:u64,
}
impl PairActor{
    fn new(i:u8,a:u8,end:u8,name:&str)->Self{
        let tag=name.as_bytes();assert!(tag.len()==3 && matches!(tag[0],b'D'|b'M'));
        let mut act=PairActor{arm:name.into(),i,end,rules:Rules::new(a),flat:tag[0]==b'M',
            detail:tag[1]-48,draws:tag[2]-48,..PairActor::default()};
        assert!(act.draws<=act.detail);
        act.far.tail=Rc::new((0..AREA).map(|k|{
            if k==0{0.}else{3.+(k/SIDE+k%SIDE)as f64*0.9}
        }).collect());
        act
    }
    fn pre(&mut self,g:Fight,depth:u8)->f64{
        if depth==0{return self.far(g.z,g.v,g.f)[coord(g.hp)]}
        if let Some(&v)=self.memo.get(&(g,depth)){return v}
        let mut price=0.;
        for &(h,b,p)in self.rules.deal(g.f,g.b).iter(){
            price+=p*self.choose(g.open(self.i,h,b),depth,false).quote;
        }
        self.memo.insert((g,depth),price);
        price
    }
    fn choose(&mut self,s:Hand,depth:u8,live:bool)->Choice{
        self.calls+=1;
        let due=enemy(self.i,s.g.z).hit;
        let keep=live||self.detail-depth<self.draws;
        let mut best=Choice{quote:1e9,..Choice::default()};
        for &y in self.menus.options(s,keep).iter(){
            if !y.available(s.g.hp){continue}
            self.quotes+=1;
            let mut cand=Choice{y,..Choice::default()};
            let hp=y.left(s.g.hp);
            if hp==[0,0]{return cand}
            if y.extra>0{
                extra_duo(self.rules.a,s,y,|child,p|{
                    let t=if live{self.pick(child)}else{self.choose(child,depth,false)};
                    cand.quote+=t.quote*p;
                });
            }else{
                let flat=self.flat && !live;
                let now=pays(hp,due,s.d+y.guard,flat);
                if now>best.quote{continue}
                cand.paid=now as u8;
                cand.quote=now+self.pre(y.next(s),if live{self.detail}else{depth-1})
            }
            if better(&cand,&best,s){best=cand}
        }
        assert!(best.quote<1e8);
        best
    }
    fn pick(&mut self,s:Hand)->Choice{
        if let Some(&v)=self.decisions.get(&s){return v}
        let val=self.choose(s,self.detail,true);
        self.decisions.insert(s,val);
        val
    }
}
