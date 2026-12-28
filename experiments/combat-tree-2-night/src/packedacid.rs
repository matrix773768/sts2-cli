// For one direct potion draw, classes factor by suit. A representative may
// have a real child only for its own ticket. Other tickets keep their first
// quotes and never inherit a decision, certificate, or further correction.
fn compact_tickets()->Vec<(u64,usize)>{
    let mut v=Vec::with_capacity(297);
    let mut skill=[Vec::new(),Vec::new(),Vec::new()];
    let mut power=[Vec::new(),Vec::new(),Vec::new()];
    for i in 1..=27{
        skill[match i{3|8|11|13|16|23|25=>1,2|4|14|18=>2,_=>0}].push(i-1)
    }
    for i in 1..=18{
        power[match i{3|7|16=>1,4|6|10|13|14=>2,_=>0}].push(i-1)
    }
    for a in 0..33{
        for (b,s) in skill.iter().enumerate(){
            for (c,p) in power.iter().enumerate(){
                let n=s.len()*p.len();
                let t=(a*31+13*b+7*c+3)%n;
                let ticket=(a*27+s[t/p.len()])*18+p[t%p.len()];
                v.push((ticket as u64,n))
            }
        }
    }
    assert_eq!(v.iter().map(|q|q.1).sum::<usize>(),16038);
    v
}
impl Search2<'_>{
    fn compressed_dose(&mut self,i:usize,j:usize)->Option<Vec<Credit>>{
        let node=&self.nodes[i];
        let (r,depth,p,f)=(if i==0{j}else{node.root},node.d+1,node.p,node.acts[j].f);
        let g=self.data.p.game;
        let init=self.states[node.id].s;
        let start=Instant::now();
        assert_eq!(generation_mass(&f.m),Some(16038));
        let mut batch=Vec::with_capacity(594);
        let mut results=vec![];
        for (ticket,n) in compact_tickets(){
            let u=reveal_generation(g,f.m,ticket).ok()?;
            assert_eq!(dose_rank(&u),ticket as usize);
            let id=self.intern(u);
            // The decision boundary in this variant is immediately after
            // the grant. A one-entry menu is a fixed quote, not a decision.
            let t=Trace2::default().go(g,&init,f,&u,0);
            results.push((id,t,n));
        }
        self.z.fuel+=350+297*1270;
        self.z.raw+=297;
        self.z.law+=start.elapsed().as_nanos();
        let unit=1./16038.;
        for (id,t,n) in results{
            let k=self.price_list(id,false)?;
            let link=self.push(id,k,depth,p*unit,(i,j),r);
            let init=self.nodes[link].price();
            batch.push(Credit{law:Outcome{id,t,p:unit},source:id,link,init});
            // NIL source denotes a permanently grouped *mass* on the
            // displayed witness. No single hidden member will be opened.
            batch.push(Credit{law:Outcome{id,t,p:(n-1)as f64*unit},source:NIL,link:NIL,init});
            self.z.estimates+=n-1;
        }
        assert!((batch.iter().map(|a|a.law.p).sum::<f64>()-1.).abs()<1e-11);
        self.can()?;
        Some(batch)
    }
    fn dump_compact(&self,q:&[Credit]){
        let mut count=0;
        for v in q.chunks_exact(2){
            let y=dose_rank(&self.states[v[0].law.id].s);
            assert_eq!(v[1].source,NIL);
            let n=(v[1].law.p*16038.).round()as usize+1;
            count+=n;
            println!("XC {y} {n} {}",scaled_t(v[1].init))
        }
        assert_eq!(count,16038)
    }
}
