// Reopen the old SOLVE-10 prefix heap after the original root has a
// complete law for every proposed action. An order hint may request a
// proposal. It can never value it or transfer another action's law.
impl Search2<'_>{
    fn signals(&self)->Vec<Request>{
        let root=&self.nodes[0];
        let mut ix=(0..root.acts.len()).collect::<Vec<_>>();
        ix.sort_by(|&a,&b|root.acts[a].v.total_cmp(&root.acts[b].v));
        let mut out=Vec::new();
        for j in ix.into_iter().take(4){
            let a=&root.acts[j];
            if a.v-root.price()>4500.{continue}
            let mut bins=HashMap::<(HpList,HpList,i32),usize>::default();
            let mut sums=Vec::<(f64,Request)>::new();
            for c in &a.kids{
                if c.link==NIL{continue}
                let v=&self.nodes[c.link];
                let b=&v.acts[v.win];
                let s=self.states[v.id].s;
                let before=hp10(s);let after=hp10(b.f.m.state);
                let damage=std::array::from_fn(|k|(before[k]-after[k]).max(0));
                let fee=((b.v+c.law.t.via)/1000.).ceil().clamp(0.,50.)as i32;
                if damage==[0;5] && fee==0{continue}
                let index=*bins.entry((before,damage,fee)).or_insert_with(||{
                    sums.push((0.,Request{source:j,before,damage,cost:fee,next:b.f,observation:code10(s)}));
                    sums.len()-1
                });
                sums[index].0+=c.law.p;
            }
            let mut ranked=sums.into_iter().map(|(p,r)|{
                // Focus on a close miss under measurable pressure. Include
                // low-probability high-loss observations in the ranking.
                let miss=(0..5).any(|k| r.before[k]>r.damage[k] && r.before[k]-r.damage[k]<=7);
                (p*(2.+f64::from(r.cost))*if miss{2.}else{1.},p,r)
            }).collect::<Vec<_>>();
            ranked.sort_by(|a,b|b.0.total_cmp(&a.0));
            for (_,p,r)in ranked.into_iter().take(4){
                if self.cfg.flags&1!=0{
                    let mut text=format!("S {} {} {} {} {}",j,r.observation,pico(p),r.cost,r.next.path);
                    use std::fmt::Write as _;
                    for x in r.before.into_iter().chain(r.damage){write!(&mut text," {x}").unwrap();}
                    println!("{text}")
                }
                out.push(r)
            }
        }
        out
    }
    fn enrich(&mut self,i:usize)->Option<()>{
        assert_eq!(i,0);
        if self.states[0].s.x[CHOICE]!=0 || self.nodes[0].hi==0.{return Some(())}
        self.can()?;
        let start=Instant::now();
        let g=self.data.p.game;let s=self.states[0].s;
        let mut pool=Pool10::new(g,s);
        let mut set=self.nodes[0].acts.iter().map(|a|a.f).collect::<Vec<_>>();
        let n=set.len();
        pool.extend(48,&[]);
        let signals=self.signals();
        let (amount,guided)=self.cfg.more();
        let hints:&[Request]=if guided{&signals}else{&[]};
        let mut m=Measure{initial:n,..Measure::default()};
        expand10(&mut pool,&mut set,n+amount,330,hints,&mut m);
        self.z.pool+=pool.edges as u64;
        self.z.signals+=signals.len()as u64;
        self.z.gen+=start.elapsed().as_nanos();
        self.z.fuel+=pool.edges as u64*710+pool.nodes as u64*170+signals.len()as u64*340;
        self.data.p.w.edges+=pool.edges as u64;
        self.data.p.w.nodes+=pool.nodes as u64;
        self.z.extra+=(set.len()-n)as u64;
        if self.cfg.flags&1!=0{
            for f in &set[n..]{
                println!("X {} {} {} {} {} {} {}",f.path,f.len,f.spent,pool.nodes,pool.edges,hints.len(),code10(f.m.state))
            }
        }
        for &f in &set[n..]{
            if self.nodes[0].acts.iter().any(|a|a.f.m.state==f.m.state&&a.f.m.draw==f.m.draw&&
               a.f.m.after==f.m.after&&a.f.m.intents==f.m.intents&&a.f.m.turn==f.m.turn&&a.f.spent<=f.spent){continue}
            self.can()?;
            verify_word(g,s,f);
            let j=self.nodes[0].acts.len();
            let b=self.bill(f);
            self.z.fuel+=1300+f.len as u64*640;
            self.nodes[0].acts.push(Move2::new(Rate{f,b}));
            if f.m.state.won(){
                self.update(0,j);
                self.record(4,0,j,NIL);
            }else if self.expand(0,j).is_none(){
                self.nodes[0].acts.pop();
                return None
            }
            self.z.delayed+=1;
        }
        Some(())
    }
}
