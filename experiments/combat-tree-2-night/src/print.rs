#[derive(Default)]
struct Mass2{
    reach:[f64;9],end:[f64;9],fixed:[f64;9],gap:[f64;9],tail:[f64;9],
    active:[f64;9], turns:f64,events:f64,forced:f64,policy:f64,attack:f64,heavy:f64,shuffle:f64,phase:f64,
    price:f64,paid:f64
}
fn pico(p:f64)->i64{(p*1e12).round()as i64}
impl Search2<'_>{
    fn commit(&self)->Front{
        let r=&self.nodes[0];let f=r.acts[r.win].f;
        let s=self.states[0].s;
        if self.cfg.mode>=5 && s.x[CHOICE]==REDRAW{boundary(self.data.p.game,s,f)}else{f}
    }
    fn trace(&self,i:usize,j:usize,p:f64,d:usize,rec:&mut Mass2){
        let a=&self.nodes[i].acts[j];
        rec.paid+=p*a.f.spent as f64;
        if a.f.m.state.won(){rec.end[d]+=p;return}
        if !a.open(){
            if i>0 && (!self.nodes[i].free()||self.cfg.mode==3){rec.fixed[d]+=p}else{rec.tail[d]+=p}
            rec.price+=p*(a.b/1000.-a.f.spent as f64);
            return
        }
        for q in &a.kids{
            let w=p*q.law.p;let t=q.law.t;
            rec.turns+=w*t.turn;rec.events+=w*t.event;rec.forced+=w*t.rule;
            rec.policy+=w*t.policy;rec.attack+=w*t.cross;rec.heavy+=w*t.heavy;
            rec.shuffle+=w*t.shuffle;rec.phase+=w*t.phase;
            rec.paid+=w*t.via/1000.;
            if q.link==NIL{
                if q.source==q.law.id{rec.end[d]+=w}
                else{rec.gap[d]+=w;rec.price+=w*q.init/1000.}
            }else{
                let v=&self.nodes[q.link];
                let real=v.free()&&self.cfg.mode!=3;
                let dep=d+usize::from(real);
                if real{
                    rec.reach[dep]+=w;
                    if v.acts.iter().filter(|a|a.f.path!=0).count()>1{rec.active[dep]+=w}
                }
                self.trace(q.link,v.win,w,dep,rec)
            }
        }
    }
    fn masses(&self,j:usize){
        let mut q=Mass2::default();
        self.trace(0,j,1.,0,&mut q);
        let part=q.end.iter().chain(&q.fixed).chain(&q.tail).chain(&q.gap).sum::<f64>();
        assert!((part-1.).abs()<1e-8);
        if self.nodes[0].free(){assert!(((q.paid+q.price)*1000.-self.nodes[0].acts[j].v).abs()<1e-4)}
        let mut line=format!("M {j}");use std::fmt::Write as _;
        for a in [q.reach,q.end,q.fixed,q.gap,q.tail,q.active]{for v in a{write!(&mut line," {}",pico(v)).unwrap();}}
        for t in [q.turns,q.events,q.forced,q.policy,q.attack,q.heavy,q.shuffle,q.phase,q.price,q.paid]{
            write!(&mut line," {}",pico(t)).unwrap()
        }
        println!("{line}")
    }
    fn record(&self,what:u8,i:usize,j:usize,k:usize){
        if self.cfg.flags&1==0{return}
        let r=&self.nodes[0];
        let (a,b,gap)=r.order();
        let id=if k==NIL{-1}else{k as i64};
        let mut line=format!("U {what} {i} {j} {id} {} {} {a} {b} {} {}",self.z.fuel,self.z.commits,scaled_t(r.price()),scaled_t(gap));
        use std::fmt::Write as _;
        for m in &r.acts{write!(&mut line," {}",scaled_t(m.v)).unwrap();}
        println!("{line}");
    }
    fn emit(&self,total:u128,detail:bool){
        let r=&self.nodes[0];let j=r.win;let a=&r.acts[j];let f=self.commit();let z=&self.z;
        let w=&self.data.p.w;let p=&self.por;
        let mut line=String::from("D");use std::fmt::Write as _;
        // D is compatible with TREE-1's transport. New costs and retained
        // mass are explicit in I / M. failed counts aborted transactions.
        for k in [code10(self.states[0].s) as u128,r.acts.len() as u128,j as u128,f.path,f.len as u128,f.spent as u128,
            f.m.draw as u128,f.m.turn as u128,r.free() as u128,scaled_t(a.v)as u128,total,z.gen,z.law,self.data.stats.net_ns,
            z.back,z.order,w.trunc as u128,(w.edges+p.edges+z.hard as u64)as u128,self.data.stats.net_calls as u128,
            z.menu_hits as u128,self.nodes.len()as u128,z.commits as u128,0,z.atom as u128,z.opened[0] as u128,
            z.opened[1]as u128,z.opened[2]as u128,self.cfg.extra as u128,z.abort as u128,0,z.menus as u128,
            z.core as u128,z.done as u128,z.raw as u128,z.miss as u128,z.reopen as u128,z.swaps as u128,p.fallback as u128]{
            write!(&mut line," {k}").unwrap()
        }
        println!("{line}");
        let mut info=String::from("I");
        for v in [z.first,z.fuel as u128,z.prep,z.group_ns,self.states.len()as u128,z.identities as u128,
             z.joins as u128,z.forced as u128,z.fixed as u128,z.attempt as u128,z.estimates as u128,z.reopen as u128,
             z.distant as u128,z.leaves as u128,w.nodes as u128,w.edges as u128,
             p.plans as u128,p.atoms as u128,p.edges as u128,p.subsets as u128,p.legal as u128,p.exact as u128,p.invalid as u128,p.alts as u128,
             z.opened[3]as u128,z.opened[4]as u128,z.opened[5]as u128,z.opened[6]as u128,z.opened[7]as u128]{
            write!(&mut info," {v}").unwrap()
        }
        println!("{info}");
        if !detail && self.cfg.flags&16==0{return}
        println!("ZC {}",self.key.collisions);
        println!("V {} {} {} {} {} {} {} {} {} {} {}",z.pushes,z.pops,z.ignored,z.open_cost,z.split_cost,z.up_cost,z.extra,z.delayed,z.signals,z.pool,self.menus[0].len());
        for k in 0..r.acts.len(){self.masses(k)}
        let flags=self.cfg.flags;
        for (i,v)in self.nodes.iter().enumerate(){
            if i>0&&flags&4==0{break}
            let s=self.states[v.id].s;
            println!("N {i} {} {} {} {} {}",v.d,v.win,code10(s),pico(v.p),v.id);
            if flags&8!=0{println!("P {i} {}",write_state(s))}
            for (idx,b)in v.acts.iter().enumerate(){
                let f=b.f;
                if flags&32!=0{verify_slate(self.data.p.game,s,f);}
                let kind=if f.m.state.won(){3}else if b.open(){1}else{0};
                println!("F {i} {idx} {} {} {} {} {} {} {} {kind} {}",f.path,f.len,f.spent,f.m.draw,
                         f.m.turn as u8,f.m.state.won() as u8,scaled_t(b.b),scaled_t(b.v));
                println!("L {i} {idx} {} {}",scaled_t(b.lo),if b.hi.is_finite(){scaled_t(b.hi)}else{-1});
                if flags&8!=0{
                    println!("H {i} {idx} {} {} {} {} {}",b.stamp,f.m.after,f.m.intents,f.m.cost,write_state(f.m.state))
                }
                if flags&2!=0{
                    for (h,c)in b.kids.iter().enumerate(){
                        let l=if c.link!=NIL{c.link as i64}else if c.source==c.law.id{-1}else{-2};
                        let y=c.law;
                        let t=y.t;
                        println!("O {i} {idx} {l} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {}",code10(self.states[y.id].s),
                            pico(y.p),scaled_t(t.via),scaled_t(t.turn),scaled_t(t.event),scaled_t(t.rule),scaled_t(t.policy),h,
                            y.id,c.source,scaled_t(c.init),scaled_t(self.value(c)),scaled_t(t.cross),scaled_t(t.heavy),scaled_t(t.shuffle),
                            scaled_t(t.phase),y.p.to_bits());
                    }
                }
            }
        }
        if flags&8!=0{
            for (i,v)in self.states.iter().enumerate(){
                let (path,len,paid)=if v.next==NIL{(0,0,0)}else{
                    let f=self.through[v.next];(f.path,f.len,f.spent)
                };
                println!("K {i} {} {path} {len} {paid} {}",v.route,write_state(v.s))
            }
        }
    }
}
fn grove(g:&Game,initial:State,net:&Net,cmd:&str,x:&mut Tokens){
    let cfg=Config2::read(x);
    let salt:u64=num(x);let n:u64=num(x);
    let mut s=if cmd=="grove"{initial}else{read_state(x)};
    let mut outer=stream(0,salt,0);
    let mut work=Work::default();let mut paid=0u64;
    for _ in 0..if cmd=="grove"{96}else{1}{
        if s.won()||telegraph(g,&s).0>170{break}
        let at=Instant::now();
        let mut q=Search2::new(g,s,net,cfg);
        q.branch2();
        q.emit(at.elapsed().as_nanos(),cmd!="grove");
        let r=&q.nodes[0];let f=q.commit();
        if cmd!="grove"{
            if n>0{
                let mut child=setup(g,initial,net,true);
                for (j,a)in r.acts.iter().enumerate(){
                    for t in 0..n{
                        let cost=suffix(&mut child,a.f,t,salt).map_or(-1,|k|k+a.f.spent as i64);
                        println!("Y {j} {t} {cost}")
                    }
                }
            }
            return
        }
        paid+=u64::from(f.spent);
        s=draw(g,f.m,&mut work,&mut outer);
    }
    println!("B {paid} {} {}",s.won()as u8,code10(s))
}
