use crate::online5::Reader5;
static LIB5:std::sync::OnceLock<Vec<Reader5>>=std::sync::OnceLock::new();
thread_local!{static EX5:std::cell::RefCell<Vec<(usize,u64,usize)>>=const{std::cell::RefCell::new(vec![])};}
fn boot5(){
    let paths=std::env::var_os("MODELS_N5").unwrap_or_default();
    LIB5.get_or_init(||std::env::split_paths(&paths).filter(|p|!p.as_os_str().is_empty()).map(|p|
        Reader5::open(p.to_str().unwrap())).collect());
}
fn price5(g:&Game,f:Front,mode:usize)->f64{
    let z=f.m;
    let cost=f.spent as f64*1000.;
    if z.state.won(){return cost}
    let m=&LIB5.get().unwrap()[mode-5];
    let finite=z.state.x[121]!=0;
    let (paid,risk)=m.predict(&math_facts(g,z),finite,false);
    cost+((paid as f64+128.*risk as f64)*1000.).round()
}
impl Search2<'_>{
    // Bottom-up substitution, preserving every installed atom, menu and link.
    // A grouped successor gets the shallow value of its actual representative,
    // with no fictitious copies of actions or of its later deepening.
    fn fixed5(&self,mode:usize)->Vec<f64>{
        let mut vals=vec![0.;self.nodes.len()];
        let mut shallow=vec![None;self.menus.len()];
        let mut root=vec![];
        let quote=|f,b|if mode==0{b}else{price5(self.data.p.game,f,mode)};
        for (i,node)in self.nodes.iter().enumerate().rev(){
            let mut best=f64::INFINITY;
            for a in &node.acts{
                let mut value=if i==0&&!node.free(){a.b}else{quote(a.f,a.b)};
                if a.open(){
                    value=a.f.spent as f64*1000.;
                    let mut mass=0.;
                    for q in &a.kids{
                        let tail=if q.link!=NIL{
                            assert!(q.link>i);vals[q.link]
                        }else if q.source==q.law.id{assert_eq!(q.init,0.);0.}else{
                            let k=self.states[q.source].rated;
                            *shallow[k].get_or_insert_with(||self.menus[k].iter().map(|a|quote(a.f,a.b)).fold(f64::INFINITY,f64::min))
                        };
                        value+=q.law.p*(q.law.t.via+tail);
                        mass+=q.law.p
                    }
                    assert!((mass-1f64).abs()<1e-8)
                }
                if mode==0{assert!((value-a.v).abs()<0.0001)}
                best=best.min(value);if i==0{root.push(value)}
            }
            vals[i]=best
        }
        root
    }
    fn detail5(&self,net:&Net,initial:State,refn:u64,salt:u64,alter:usize){
        let g=self.data.p.game;
        let mut t=setup(g,initial,net,true);
        let original=self.fixed5(0);
        let fixed=if alter>0{self.fixed5(alter)}else{original};
        for (j,a)in self.nodes[0].acts.iter().enumerate(){
            let mut q=Mass2::default();
            self.trace(0,j,1.,0,&mut q);
            let part=q.end.iter().chain(&q.fixed).chain(&q.tail).chain(&q.gap).sum::<f64>();
            assert!((part-1.).abs()<1e-8);
            if self.nodes[0].free(){assert!(((q.paid+q.price)*1000.-a.v).abs()<1e-4)}
            let(id,at,n)=EX5.with(|v|v.borrow()[j]);
            let more=if alter>0 && self.nodes[0].free(){price5(g,a.f,alter)}else{a.b};
            print!("Q {j} {} {} {} {} {} {} {} {} {id} {at} {n} {} {} {} {} {} {}",
                a.f.path,a.f.len,a.f.spent,scaled_t(a.b),scaled_t(a.v),scaled_t(more),scaled_t(fixed[j]),a.stamp,
                pico(q.reach[2]),pico(q.reach[3]),pico(q.gap.iter().sum()),pico(q.tail.iter().sum()),pico(q.paid),pico(q.price));
            for k in 0..refn{
                let y=suffix(&mut t,a.f,k,salt).map_or(-1,|x|x+i64::from(a.f.spent));
                print!(" {y}")
            }
            println!()
        }
    }
}
fn fight5(g:&Game,initial:State,net:&Net,cmd:&str,x:&mut Tokens){
    let cfg=Config2::read(x);let outer:u64=num(x);let refn:u64=num(x);let alter:usize=num(x);
    let mut s=if cmd=="compare5"{read_state(x)}else{initial};
    let mut w=Work::default();let mut ar=stream(0,outer,0);
    let mut total=0u64;let mut policy=0u128;
    for step in 0..96{
        if s.won()||telegraph(g,&s).0>170{break}
        let start=Instant::now();
        let mut q=Search2::new(g,s,net,cfg);
        if cfg.flags&128!=0{EX5.with(|v|*v.borrow_mut()=vec![(0,0,0);q.nodes[0].acts.len()])}
        q.branch2();
        let r=&q.nodes[0];let f=q.commit();let dt=start.elapsed().as_nanos();policy+=dt;
        println!("T {step} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {}",
            f.path,f.len,f.spent,r.win,r.acts.len(),scaled_t(r.price()),q.z.fuel,q.z.done,q.z.miss,
            q.z.leaves,q.data.stats.net_calls,q.data.stats.net_ns,q.z.gen,q.z.menus,q.z.commits,dt,code10(s));
        if cmd=="compare5"{q.detail5(net,initial,refn,outer,alter);return}
        total+=u64::from(f.spent);s=draw(g,f.m,&mut w,&mut ar);
    }
    println!("B {total} {} {} {policy}",s.won()as u8,code10(s))
}
