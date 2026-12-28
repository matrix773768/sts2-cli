// Specific deterministic partitions of the entire public Cartesian law.
// Used only when the 3 card identities bijectively enumerate first decisions.
fn dose_rank(s:&State)->usize{
    ((s.x[378]as usize-1)*27+s.x[379]as usize-1)*18+s.x[380]as usize-1
}
impl Search2<'_>{
    fn rotate_acid(&self,law:&[Outcome])->Option<Vec<usize>>{
        let mut ids=vec![NIL;16038];
        for z in law{
            let p=&self.states[z.id];
            if p.s.x[377]!=197||p.s.x[378]==0||p.route>=4{return None}
            let j=dose_rank(&p.s);
            if ids[j]!=NIL{return None}
            ids[j]=z.id;
        }
        let class=self.cfg.study&16384!=0;
        let group=|j:usize|{
            let a=j/486;
            let b=j/18%27;let c=j%18;
            let bc=if class{match b+1{3|8|11|13|16|23|25=>1,2|4|14|18=>2,_=>0}}else{b%3};
            let cc=if class{match c+1{3|7|16=>1,4|6|10|13|14=>2,_=>0}}else{c%3};
            a*9+bc*3+cc
        };
        let mut groups=vec![vec![];297];
        for (j,z) in ids.into_iter().enumerate(){groups[group(j)].push(z)}
        let mut rep=[0usize;297];
        for (k,v) in groups.iter().enumerate(){
            let a=k/9;let b=k/3%3;let c=k%3;
            // Cycle through the class instead of repeating lexicographic
            // first cards at every Attack. No valuation or actual RNG input.
            let slot=if class{(a*31+13*b+7*c+3)%v.len()}
            else{((a*5+3*c+2*b)%9)*6+((a/3+2*b+c)%6)};
            rep[k]=v[slot]
        }
        Some(law.iter().map(|z|rep[group(dose_rank(&self.states[z.id].s))]).collect())
    }
    // Offline diagnostic. Price exactly one legal, predeclared edge,
    // without touching the search loop or claiming a best root decision.
    fn dose(&mut self,t:Instant){
        let s=self.states[0].s;
        let g=self.data.p.game;
        let mut m=[0;96];let n=legal(g,s,&mut m);assert!(m[..n].contains(&82));
        self.nodes[0].acts[0].f=short_front(play(g,s,82),82);
        self.z.attempt=1;
        let q=self.prepare_law(0,0).expect("single-cartesian-edge");
        assert_eq!(q.len(),16038);
        let price=q.iter().map(|a|a.init*a.law.p).sum::<f64>();
        let time=t.elapsed().as_nanos();
        println!("XA {time} {} {} {} {} {} {} {} {} {}",scaled_t(price),self.z.menus,self.z.estimates,
                  self.z.gen,self.z.law,self.z.prep,self.z.group_ns,self.z.fuel,self.z.leaves);
        if self.cfg.flags&2!=0{
            for a in q {
                let x=dose_rank(&self.states[a.law.id].s);
                let y=dose_rank(&self.states[a.source].s);
                let k=self.states[a.source].rated;
                let action=self.menus[k].iter().min_by(|a,b|a.b.total_cmp(&b.b)).unwrap();
                println!("XB {x} {y} {} {} {} {}",scaled_t(a.init),a.law.p.to_bits(),action.f.path,action.f.len)
            }
        }
    }
}
