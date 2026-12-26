// Alternative independent lower bound. Only a public state that awaits a
// random reveal is retained between calls. Expand the full action tree in
// reverse code order. No incumbent supplied by the upper policy or main DP.
type BeforeKey=(State,u8,u8,u8,u8,usize,bool);
struct FloorReader{
    game:Game,turns:u8,rolls:u8,b:u128,c:u128,limit:u64,cap:usize,visited:u64,edges:u64,
    values:HashMap<BeforeKey,U>,
    distributions:HashMap<(Bag,Bag,u8),Rc<Deal>>,
    scale:Vec<Vec<U>>,
}
impl FloorReader{
    fn reveal(&mut self,m:Move,t:u8,r:u8)->Result5<U>{
        let mut s=m.state;
        if s.x[FORK]!=0{
            let key=(s,t,r,m.draw,m.intents,m.after,m.turn);
            if let Some(&v)=self.values.get(&key){return Ok(v)}
            if self.values.len()>=self.cap{return Err("floor-cache")}
            let (d,opts)=special(&self.game,m,true);
            assert_eq!(self.c%d as u128,0);
            let mut v=ZERO;
            for (y,w) in opts{if !y.won(){v.plus(self.minimum(y,t,r)?,w)}}
            v=v.wide(self.c/d as u128);
            self.values.insert(key,v);return Ok(v)
        }
        let mut k=m.draw.min(10-size(s.h));
        while k!=0 && s.x[TOP]>0{
            let card=s.x[TOP]as usize-1;
            assert!(count(s.b,card)>0);
            s.b-=one(card);s.h+=one(card);s.x[TOP]=s.x[TAIL];for j in TAIL..TAIL+3{s.x[j]=s.x[j+1]}s.x[TAIL+3]=0;k-=1;
        }
        let key=(s,t,r,k,m.intents,m.after,m.turn);
        if let Some(&v)=self.values.get(&key){return Ok(v)}
        if self.values.len()>=self.cap{return Err("floor-cache")}
        if self.distributions.len()>40000{self.distributions.clear()}
        let g=self.distributions.entry((s.b,s.r,k)).or_insert_with(||Rc::new(physical(s.b,s.r,k))).clone();
        let phases=if self.game.enemy==118&&m.intents!=0{vec![3,3,3,2,2]}else if m.intents==0{vec![s.x[PH]]}else{(0..8).rev().filter(|j|m.intents&(1<<j)!=0).collect::<Vec<u8>>()};
        let mut sum=ZERO;let mut mass=0;
        for &(hand,bag,mut trash,n) in g.rows.iter().rev(){
            if m.after<TYPES{trash+=one(m.after)}
            let mut y=State{h:s.h+hand,b:bag,r:trash,x:s.x};
            if y.x[CHOICE]==13&&size(y.h)<=1{
                y.x[D]+=y.x[RAGE];fan(&mut y);
                y.r+=y.h+one(y.x[WAIT]as usize-1);y.h=0;
                y.x[WAIT]=0;y.x[CHOICE]=0;
            }
            for j in phases.iter(){
                y.x[PH]=*j;
                sum.plus(self.minimum(y,t,r)?,n);mass+=n
            }
        }
        assert_eq!(mass,g.den*phases.len()as u64);
        let common=if m.turn{self.b}else{self.c};
        assert_eq!(common%mass as u128,0);
        let v=sum.wide(common/mass as u128);
        self.values.insert(key,v);
        Ok(v)
    }
    fn minimum(&mut self,s:State,t:u8,r:u8)->Result5<U>{
        self.visited+=1;
        if self.visited>self.limit{return Err("floor-nodes")}
        assert!(t>0&&t<=self.turns&&!s.won());
        let mut buf=[0;96];let n=auditor_menu(&self.game,s,&mut buf);
        let mut best=INF;
        for &a in &buf[..n]{
            let m=play(&self.game,s,a);
            let paid=self.scale[t as usize][r as usize].mul(m.cost as u64);
            // Immediate cost cannot be offset by future healing.
            if best<=paid{continue}
            self.edges+=1;
            let mut cost=if m.state.won()||m.turn&&t==1{ZERO}
            else if m.turn{
                let mut v=self.reveal(m,t-1,self.rolls)?;
                for _ in 0..r{v=v.wide(self.c)}
                v
            }else if m.draw>0{
                if r==0{return Err("floor-credit")}
                self.reveal(m,t,r-1)?
            }else{self.minimum(m.state,t,r)?};
            if m.cost!=0{cost.plus(paid,1)}
            if cost<best{best=cost}
        }
        assert_ne!(best,INF);
        Ok(best)
    }
}
fn floor5(game:Game,s:State,x:&mut Tokens)->Result5<String>{
    let start=Instant::now();
    let t=num::<u8>(x);let r=num::<u8>(x);let b=num(x);let c=num(x);let limit=num(x);let cap=num(x);
    let open=num::<u8>(x);
    let mut tab=vec![vec![unit_one()]];
    let mut unit=unit_one();
    for _ in 0..t{
        unit=unit.wide(b);let mut q=vec![unit];
        for _ in 0..r{unit=unit.wide(c);q.push(unit)}
        tab.push(q)
    }
    let mut a=FloorReader{game,turns:t,rolls:r,b,c,limit,cap,visited:0,edges:0,values:HashMap::default(),
        distributions:HashMap::default(),scale:tab};
    let low=if open==0{a.minimum(s,t,r)?}else{
        assert_eq!(s.h,0);
        let mut m=Move::new(s);m.turn=true;m.draw=5;unit=unit.wide(b);a.reveal(m,t,r)?
    };
    Ok(format!("{} {} {} {} {} {}",low.text(),unit.text(),a.values.len(),a.visited,a.edges,start.elapsed().as_nanos()))
}
