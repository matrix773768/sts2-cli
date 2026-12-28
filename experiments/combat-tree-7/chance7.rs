// Solve a real (possibly grouped) child before ranking its future actions.
// The public state id must match. A zero hit stops the subtree, never
// substitutes an action on a different hand or alters a probability.
#[derive(Default)]
struct Chance7{
    tried:HashMap<usize,bool>,nodes:u64,edges:u64,rows:u64,omitted:u64,checks:u64,
    reuse:u64,closed:u64,novel:u64,charged:u64,ns:u128,mass:f64,
}
fn scope7(opts:u32)->(u64,u32,u64){
    let long=opts&32768!=0;
    let n=if long{128}else{36};
    let life=if opts&8192!=0{61}else{33};
    let cap=if opts&16384!=0{5600}else{1100};
    (n,life,cap)
}
impl Search2<'_>{
    fn zero7(&mut self,e:Outcome,src:usize,p:f64)->Option<bool>{
        let opts=self.cfg.flags>>16;let id=e.id;
        if opts&1024==0||self.states[id].route==4{return Some(false)}
        let memo=&mut self.chance7;
        if let Some(&ok)=memo.tried.get(&id){memo.reuse+=1;return Some(ok)}
        let (n,h,cap)=scope7(opts);
        if memo.nodes>=cap{return Some(false)}
        let s=self.states[id].s;
        if s.x[121]!=0||forced_only(&s)||s.x[CHOICE]==REDRAW||proof5::situation(&s).1>h{return Some(false)}
        let later=opts&2048!=0;
        if later{
            let menu=self.price_list(src,false)?;
            if self.menus[menu].iter().any(|a|a.b<=1e-8){return Some(false)}
        }
        let start=Instant::now();
        let mut dp=Engine7::new(n,48,31);
        let z=dp.eval(self.data.p.game,(s,12,0),1);
        let ok=z.hi==0;
        let log=&mut self.chance7;
        log.ns+=start.elapsed().as_nanos();
        log.nodes+=dp.m.nodes;log.edges+=dp.m.edges;log.rows+=dp.m.rows;log.omitted+=dp.m.omitted;
        if opts&4096!=0{
            let bill=300+dp.m.nodes*2450+dp.m.edges*380+dp.m.rows*170;
            log.charged+=bill;self.z.fuel+=bill
        }
        log.tried.insert(id,ok);log.checks+=1;
        if ok{
            assert!(z.pots==0&&z.top==0&&z.lo==0);
            log.closed+=1;log.novel+=later as u64;log.mass+=p*e.p;
            if opts&512!=0{
                println!("U7 {id} {src} {n} {} {} {} {}",z.a,dp.m.nodes,dp.m.rows,write_state(s))
            }
        }
        Some(ok)
    }
    fn report7(&self,step:usize){
        let f=&self.chance7;
        println!("C7 {step} {} {} {} {} {} {} {} {} {} {} {} {} {}",
           f.nodes,f.edges,f.rows,f.omitted,f.checks,f.reuse,f.closed,f.novel,f.charged,f.ns,pico(f.mass),self.z.fuel,self.z.menus)
    }
}
