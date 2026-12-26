// Conditional objective only: minimize loss through the next enemy action.
// Fractions are reduced before multiplication, overflow checks stay enabled.
#[derive(Copy,Clone,PartialEq,Eq)]
struct Part(u128,u128);
fn gcd(mut x:u128,mut y:u128)->u128{while y!=0{let r=x%y;x=y;y=r}x}
impl Part {
    fn sum(self,p:Part)->Self{
        let k=gcd(self.1,p.1);
        let n=self.0*(p.1/k)+p.0*(self.1/k);
        let d=(self.1/k)*p.1;
        let g=gcd(n,d);Part(n/g,d/g)
    }
    fn scale(self,w:u64,d:u64)->Self{
        let n=self.0*(w as u128);let x=self.1*d as u128;let g=gcd(n,x);
        Part(n/g,x/g)
    }
    fn less(self,b:Self)->bool{self.0*b.1<b.0*self.1}
}
struct Short{
    g:Game, table:HashMap<State,(Part,u8)>,cap:usize,edges:u64,n:u64,
}
impl Short{
    fn score(&mut self,s:State)->Result5<(Part,u8)>{
        if let Some(&v)=self.table.get(&s){return Ok(v)}
        self.n+=1;
        if self.n>self.cap as u64{return Err("short-cap")}
        let mut best=Part(10000,1);let mut chosen=255;
        let mut acts=[0u8;96];let n=legal(&self.g,s,&mut acts);assert!(n!=0);
        // Optimization only. Prefer immediate protection, then ending the turn,
        // then new information. No assumed value for the cards still unread.
        let mut proposals=Vec::with_capacity(n);
        for &a in &acts[..n]{
            let m=play(&self.g,s,a);
            let weight=if m.state.won(){0}else if armor(&m.state.x)>armor(&s.x){1}
                       else if m.turn{2}else if m.draw>0{3}else{4};
            proposals.push(((m.cost,weight,a),m));
        }
        proposals.sort_unstable_by_key(|q|q.0);
        for ((cost,_,a),m)in proposals{
            self.edges+=1;
            let mut e=Part(cost as u128,1);
            if !e.less(best){continue}
            if !m.turn&&!m.state.won(){
                let (d,out)=branches(&self.g,m,false);
                assert_eq!(d,out.iter().map(|x|x.1).sum::<u64>());
                for (y,w) in out{
                    if !y.won(){e=e.sum(self.score(y)?.0.scale(w,d))}
                    if !e.less(best){break}
                }
            }
            if e.less(best){best=e;chosen=a}
            if best.0==0{break}
        }
        assert!(chosen!=255);
        self.table.insert(s,(best,chosen));
        Ok((best,chosen))
    }
    // Compact contingent policy, independent random outcome generation.
    fn confirm(&self,s:State,seen:&mut HashMap<State,Part>)->Part{
        if let Some(&v)=seen.get(&s){return v}
        let (expect,a)=self.table[&s];let mut acts=[0;96];let n=auditor_menu(&self.g,s,&mut acts);
        assert!(acts[..n].contains(&a));
        let m=play(&self.g,s,a);
        let mut z=Part(m.cost as u128,1);
        if !m.turn&&!m.state.won(){
            let (d,out)=branches(&self.g,m,true);
            assert_eq!(d,out.iter().map(|v|v.1).sum::<u64>());
            for (y,w) in out{if !y.won(){z=z.sum(self.confirm(y,seen).scale(w,d))}}
        }
        assert!(z==expect);seen.insert(s,z);z
    }
}
fn horizon(game:Game,s:State,x:&mut Tokens)->Result5<String>{
    let start=Instant::now();let cap=num(x);
    let mut core=Short{g:game,table:HashMap::default(),cap,edges:0,n:0};
    let (v,a)=core.score(s)?;
    let solve=start.elapsed().as_nanos();
    let mut seen=HashMap::default();
    assert!(core.confirm(s,&mut seen)==v);
    let mut path=vec![];
    for (st,val)in seen{
        let action=core.table[&st].1;
        path.push(format!("{} {action} {} {}",write_state(st),val.0,val.1))
    }
    path.sort_unstable();
    Ok(format!("{} {} {a} {} {} {solve} {} {}",v.0,v.1,core.n,core.edges,start.elapsed().as_nanos(),path.len())+" "+&path.join(" "))
}
