// Independent proof reader. Cache after observation, do not use solver memo,
// menu, deal weights, boundary integration, pruning or stored Q values.
// Shared components: exact limbs, public state, primitive effects, physical deals.
struct Reader {
    game:Game,
    n:u64,limit:u64,cap:usize,
    table:HashMap<Key,U>, paths:HashMap<Key,u8>,
    credit:u8,b:u128,c:u128,scale:Vec<U>, forced:bool,edges:u64,
}
impl Reader{
    fn sum(&mut self,m:Move,t:u8,r:u8,scale:u128)->Result5<U>{
        let (d,out)=branches(&self.game,m,true);
        assert_eq!(scale%d as u128,0);
        let mut val=ZERO;
        for (s,w) in out{
            if !s.won(){val.plus(self.node(s,t,r)?,w)}
        }
        Ok(val.wide(scale/d as u128))
    }
    fn node(&mut self,s:State,t:u8,r:u8)->Result5<U>{
        let key=(s,t,r);
        if let Some(&v)=self.table.get(&key){return Ok(v)}
        assert!(!s.won()&&t>0);
        self.n+=1;
        if self.n>self.limit||self.table.len()>=self.cap{return Err("reader-cap")}
        let mut menu=[0u8;96];
        let n=auditor_menu(&self.game,s,&mut menu);
        assert!(n>0);
        let a=if self.forced{Some(*self.paths.get(&key).ok_or("absent-action")?)}else{None};
        let mut result=INF;
        for &act in &menu[..n]{
            if a.is_some()&&a!=Some(act){continue}
            let m=play(&self.game,s,act);
            self.edges+=1;
            let mut v=if m.state.won(){ZERO}
            else if m.turn&&t==1{
                if self.forced{return Err("no-win")}
                ZERO
            }else if m.turn{
                let mut v=self.sum(m,t-1,self.credit,self.b)?;
                for _ in 0..r{v=v.wide(self.c)}
                v
            }else if m.draw>0{
                assert!(r>0);
                self.sum(m,t,r-1,self.c)?
            }else{
                self.node(m.state,t,r)?
            };
            if m.cost>0{
                let mut one=self.scale[t as usize-1].wide(self.b);
                for _ in 0..r{one=one.wide(self.c)}
                v.plus(one,m.cost as u64)
            }
            result=result.min(v)
        }
        if result==INF{return Err("no-legal-action")}
        self.table.insert(key,result);
        Ok(result)
    }
}
fn inspect5(game:Game,s:State,x:&mut Tokens)->Result5<String>{
    let st=Instant::now();
    let t=num::<u8>(x);let credit=num::<u8>(x);let b=num(x);let c=num(x);let limit=num(x);let cap=num(x);
    let open=num::<u8>(x);let file=x.next().unwrap();
    let mut reader=Reader{game,n:0,limit,cap,table:HashMap::default(),paths:HashMap::default(),credit,b,c,edges:0,forced:file!="-",scale:vec![unit_one()]};
    if reader.forced{
        for raw in io::BufReader::new(File::open(file).unwrap()).lines(){
            let row=raw.unwrap();let mut l=row.split_whitespace();
            let key=(read_state(&mut l),num(&mut l),num(&mut l));
            if reader.paths.insert(key,num(&mut l)).is_some(){return Err("duplicate-key")}
            assert!(l.next().is_none())
        }
    }
    for i in 0..t{
        let mut v=reader.scale[i as usize].wide(b);
        for _ in 0..credit{v=v.wide(c)}
        reader.scale.push(v)
    }
    let mut denominator=reader.scale[t as usize];
    let f=if open==0{
        reader.node(s,t,credit)?
    }else{
        assert_eq!(s.h,0);
        let mut m=Move::new(s);m.turn=true;m.draw=5;
        denominator=denominator.wide(b);
        reader.sum(m,t,credit,b)?
    };
    if reader.forced&&reader.paths.len()!=reader.table.len(){return Err("unvisited-entry")}
    Ok(format!("{} {} {} {} {}",f.text(),denominator.text(),reader.table.len(),reader.edges,st.elapsed().as_nanos()))
}
