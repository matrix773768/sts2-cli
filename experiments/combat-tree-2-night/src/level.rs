// Exact second-layer reference without retaining a tree of leaf actions.
// Keep D1 until a whole new layer exists. Cross-parent memoization only
// at identical public states, remaining depth, proposer and cost semantics.
#[derive(Clone,Copy,Default)]
struct LayerBill{
    v:f64,reach:f64,end:f64,charge:f64,choice:usize
}
impl LayerBill{
    fn from(f:Front)->Self{
        let terminal=f.m.state.won();
        let fee=f.spent as f64*1000.;
        Self{v:fee,charge:fee,end:if terminal{1.}else{0.},..Self::default()}
    }
    fn plus(&mut self,other:Self,y:Outcome){
        self.v+=y.p*(y.t.via+other.v);
        self.charge+=y.p*(y.t.via+other.charge);
        self.reach+=y.p*other.reach;self.end+=y.p*other.end;
    }
    fn ints(&self)->String{
        format!("{} {} {} {}",scaled_t(self.v),pico(self.reach),pico(self.end),scaled_t(self.charge))
    }
}
#[derive(Default)]
struct Levels{raw:usize,epochs:usize,saved:usize,pages:usize,skipped:usize}
impl Search2<'_>{
    fn clean(&mut self,stats:&mut Levels){
        if self.states.len()<26000 && self.z.leaves<105000 && self.z.raw<185000{return}
        self.states.clear();self.key.slots.fill(0);
        self.through.clear();self.menus.clear();
        stats.raw+=self.z.raw;stats.epochs+=1;
        self.z.raw=0;self.z.leaves=0;
    }
    fn second_bill(&mut self,s:State,v:&Node2,stats:&mut Levels)->Option<LayerBill>{
        let mut best=LayerBill::default();
        for (j,a)in v.acts.iter().enumerate(){
            let f=a.f;
            let mut bill=LayerBill::from(f);
            if !f.m.state.won(){
                self.clean(stats);
                self.can()?;
                let id=self.intern(s);
                self.z.attempt+=1;
                let law=self.law2(id,f)?;
                for y in law{
                    let mut b=LayerBill::default();
                    if self.states[y.id].route==4{
                        b.end=1.
                    }else{
                        let k=self.price_list(y.id,false)?;
                        let menus=&self.menus[k];
                        let mut win=&menus[0];
                        for u in &menus[1..]{
                            if u.b<win.b-1e-8{win=u}
                        }
                        b.v=win.b;
                        b.charge=win.f.spent as f64*1000.;
                        if v.free() && menus.len()>1{b.reach=1.}
                        if win.f.m.state.won(){b.end=1.}
                    }
                    bill.plus(b,y)
                }
                self.can()?;
                self.z.commits+=1
            }
            if j==0||bill.v<best.v-1e-8{bill.choice=j;best=bill}
        }
        Some(best)
    }
    fn flatten(&mut self,upper:&Search2,stats:&mut Levels,flags:u32)->Option<Vec<LayerBill>>{
        let root=&upper.nodes[0];
        let mut roots=Vec::new();
        let mut memo=vec![None;upper.states.len()];
        for (j,a)in root.acts.iter().enumerate(){
            let mut total=LayerBill::from(a.f);
            assert!(a.open() || a.f.m.state.won());
            for q in &a.kids{
                let mut b=LayerBill::default();
                if q.link==NIL{
                    assert_eq!(q.source,q.law.id);b.end=1.;
                }else{
                    let v=&upper.nodes[q.link];
                    let s=upper.states[v.id].s;
                    stats.pages+=1;
                    if let Some(bill)=memo[v.id]{b=bill;stats.saved+=1;stats.skipped+=v.acts.len()}
                    else{
                        b=self.second_bill(s,v,stats)?;
                        memo[v.id]=Some(b);
                    }
                    if flags&1!=0{
                        println!("R {j} {} {} {} {} {} {} {} {}",v.id,code10(s),pico(q.law.p),
                            scaled_t(q.law.t.via),v.win,scaled_t(v.price()),b.choice,b.ints());
                    }
                }
                total.plus(b,q.law)
            }
            assert!(total.v>=total.charge-1e-6);
            roots.push(total);
        }
        Some(roots)
    }
}
fn level(g:&Game,s:State,net:&Net,x:&mut Tokens){
    let mut cfg=Config2::read(x);let flags=cfg.flags;
    assert_eq!((cfg.mode,cfg.groups,cfg.depth),(0,0,2));
    cfg.depth=1;cfg.flags=0;
    let at=Instant::now();
    let mut top=Search2::new(g,s,net,cfg);
    top.branch2();
    let d1=at.elapsed().as_nanos();
    top.emit(d1,true);
    let r=&top.nodes[0];
    if top.z.done==0||!r.free(){
        println!("B 0 {} {} {d1} 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0",r.win,scaled_t(r.price()));
        return
    }
    let mut bank=Search2::blank(g,s,net,cfg);
    bank.z.fuel=top.z.fuel;bank.z.menus=top.z.menus;
    let mut c=Levels::default();
    let mut choice=r.win;let mut price=r.price();let mut depth=1;
    if let Some(roots)=bank.flatten(&top,&mut c,flags){
        depth=2;price=f64::INFINITY;
        for (j,b)in roots.iter().enumerate(){
            if b.v<price-1e-8{choice=j;price=b.v}
            println!("Y {j} {}",b.ints())
        }
    }
    let z=&bank.z;
    println!("B {depth} {choice} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {}",
        scaled_t(price),at.elapsed().as_nanos(),z.fuel,z.miss,z.menus,c.raw+z.raw,c.epochs,c.saved,
        c.pages,c.skipped,z.commits,z.gen,z.law,z.prep,bank.data.stats.net_ns,bank.data.stats.net_calls,z.menu_hits);
}
