// Return the anchor and whether the frozen inner proposer would have
// found another action. No second action is priced on the cheap path.
fn mu_status(p:&mut Propose,s:State)->Option<(Front,bool,bool)>{
    let f=cheap10(p,s)?;
    if forced_only(&s)||(f.m.state.won()&&f.spent==0){return Some((f,false,false))}
    // The two proposal styles traverse the same DFS in the absence of
    // a win. No intermediate choice means boundary() leaves the terminal
    // Move unchanged. Two distinct Moves force at least one alternative.
    if p.win.is_none() && !p.early_choice{
        if let Some(first)=p.queue.first(){
            if p.queue.iter().any(|v|v.f.m!=first.f.m){return Some((f,true,false))}
        }
    }
    let m=inventory(p,s,2,180)?;
    assert!(m[0].path==f.path && !different(m[0],f));
    Some((f,m.len()>1,true))
}
impl TreeT<'_>{
    fn widen(&mut self,frac:usize,random:bool){
        let t=Instant::now();
        let mut lookup=HashMap::<State,usize>::default();
        let mut groups:Vec<(f64,Vec<usize>)>=vec![];
        for (i,x) in self.nodes.iter().enumerate().skip(1){
            let gain=(x.min()/1000.).min(30.);
            let gap=(self.nodes[0].acts[x.root].v-self.nodes[0].min()).max(0.)/1000.;
            let value=x.reach*(0.10+gain)/(1.+gap/2.);
            let ix=*lookup.entry(x.s).or_insert_with(||{groups.push((0.,vec![]));groups.len()-1});
            groups[ix].0+=value;groups[ix].1.push(i)
        }
        groups.sort_by_key(|v|std::cmp::Reverse(if random{code10(self.nodes[v.1[0]].s)}else{scaled_t(v.0) as u64}));
        let quota=(groups.len()*frac+50)/100;
        self.z.quota=quota;
        self.z.order+=t.elapsed().as_nanos();
        for (_,ids) in groups.into_iter().take(quota){
            let s=self.nodes[ids[0]].s;
            let t=Instant::now();
            let menu=inventory(&mut self.t.p,s,2,180).expect("verified live inner menu");
            self.z.gen+=t.elapsed().as_nanos();
            assert!(menu.len()>1 && !forced_only(&s));
            let anchor=&self.nodes[ids[0]].acts[0];
            assert!(anchor.f.path==menu[0].path && !different(anchor.f,menu[0]));
            let mut extra=vec![];
            for &f in &menu[1..]{extra.push((f,self.t.price(f) as f64));}
            self.z.aug+=1;
            for i in ids{
                let x=&mut self.nodes[i];
                for &(f,v) in &extra{
                    if v<x.min()-1e-8{x.win=x.acts.len()}
                    x.acts.push(ArmT{f,base:v,v,kind:if f.m.state.won(){3}else{0},children:vec![]});
                }
                let (p,k)=x.parent.unwrap();
                if x.win!=0{self.z.switches+=1;self.backup(p,k)}
                if self.log{println!("J {i} {} {}",self.nodes[0].win,scaled_t(self.nodes[0].min()))}
            }
        }
        if self.log{self.snapshot(5)}
    }
}
