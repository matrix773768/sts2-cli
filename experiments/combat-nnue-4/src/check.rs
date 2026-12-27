// Cold audit uses the prior reader and its explicit independent bill loop.
// Do not call Advisor, actual, proceed, suffix or the training encoder here.
struct Review<'a>{
    g:&'a Game, net:&'a Net, p:Propose<'a>, basic:HashMap<State,Front>,
    inner:HashMap<State,Front>, rule:HashMap<State,(Front,bool)>, calls:u64,
    skipped:u64, teacher:bool,n:u64,width:usize
}
impl Review<'_>{
    fn select(&mut self,s:State,left:u8)->Option<(Front,u8)>{
        if left==0{
            let f=if let Some(&f)=self.basic.get(&s){f}else{
                let m=inventory(&mut self.p,s,11,180)?;
                let f=m[cold_choice(self.g,self.net,&m)];
                verify_word(self.g,s,f);
                if self.basic.len()<20000{self.basic.insert(s,f);}
                f
            };
            return Some((f,0))
        }
        if let Some(&(f,u))=self.rule.get(&s){return Some((f,left-u8::from(u)))}
        let m=inventory(&mut self.p,s,11,180)?;
        let free=m.len()>1 && !forced_only(&s);
        let mut choice=0;
        if free{
            let mut costs=Vec::new();
            for (i,&f) in m.iter().enumerate().skip(1){
                costs.push((i64::from(f.spent)*1000+if f.m.state.won(){0}else{self.net.bill(self.g,f)},i));
            }
            costs.sort();
            let mut min=i64::MAX;
            for (j,&f) in m.iter().enumerate(){
                if j!=0 && !costs.iter().take(self.width-1).any(|x|x.1==j){continue}
                let mut val=0;
                for i in 0..self.n{
                    let u=independent(self.g,self.net,f,0x625207,i,self.teacher,&mut self.inner,&mut self.p);
                    if u<0{
                        // The production loop may have stopped earlier on a nonnegative bound.
                        if val>=min{self.skipped+=1;break}
                        return None
                    }
                    val+=u+i64::from(f.spent);
                }
                if val<min{min=val;choice=j}
            }
            self.calls+=1;
        }
        let f=m[choice];
        verify_word(self.g,s,f);
        if self.rule.len()<12000{self.rule.insert(s,(f,free));}
        Some((f,left-u8::from(free)))
    }
    fn play(&mut self,f:Front,d:u8,idx:u64,shift:u64)->Option<i64>{
        if d==0{return Some(independent(self.g,self.net,f,shift,idx,true,&mut self.basic,&mut self.p))}
        let mut r=stream(idx,shift,12);
        let mut fee=0;
        let mut rem=d;
        let mut m=f.m;
        for k in 0..=96{
            let s=draw(self.g,m,&mut self.p.w,&mut r);
            if s.won(){return Some(fee)}
            if k==96 || telegraph(self.g,&s).0>170{return None}
            let (action,depth)=self.select(s,rem)?;
            let (next,spent)=advance(self.g,s,&path9(action),true);
            fee+=spent as i64;rem=depth;m=next;
        }
        None
    }
    // Return a tree of integer edge masses for Python Fraction. Enumerate
    // physical slots, then merge identical states by complete equality.
    fn mass(&mut self,m:Move,d:u8,ttl:usize){
        assert!(ttl>0);
        let (total,b)=branches(self.g,m,true);
        let mut rows:Vec<(State,u64)>=Vec::new();
        for (s,w) in b{
            if let Some(v)=rows.iter_mut().find(|v|v.0==s){v.1+=w}else{rows.push((s,w))}
        }
        assert_eq!(total,rows.iter().map(|v|v.1).sum::<u64>());
        print!(" {total} {}",rows.len());
        for (s,w) in rows{
            if s.won(){print!(" {w} -1");continue}
            let (a,left)=self.select(s,d).unwrap();
            print!(" {w} {}",a.spent);
            self.mass(a.m,left,ttl-1)
        }
    }
}
fn cold4(g:&Game,initial:State,net:&Net,x:&mut Tokens){
    let mut visit=stream(0,num(x),0);
    let phases:usize=num(x);
    let mut h=Review{g,net,p:Propose::new(g,initial),basic:HashMap::default(),inner:HashMap::default(),
        rule:HashMap::default(),calls:0,skipped:0,teacher:num::<u8>(x)==1,n:num(x),width:num(x)};
    let d=num(x);
    let paired=num::<u8>(x)>0;
    let exact=num::<u8>(x)>0;
    let mut state=initial;
    for j in 0..phases{
        let k:usize=num(x);let salt=num(x);let mask:u32=num(x);let count:u64=num(x);
        let menu=inventory(&mut h.p,state,11,180).unwrap();
        checked(g,state,&menu);
        for (i,&f) in menu.iter().enumerate(){
            if mask>>i&1==0{continue}
            let p=1000*i64::from(f.spent)+if f.m.state.won(){0}else{net.bill(g,f)};
            print!("Q {j} {i} {} {} {} {p}",f.path,f.len,f.spent);
            if exact{h.mass(f.m,d,97)}else if !f.m.state.won(){
                for z in 0..count{
                    print!(" {}",h.play(f,d,z,salt).unwrap_or(-1));
                    if paired{print!(" {}",h.play(f,0,z,salt).unwrap_or(-1))}
                }
            }
            println!()
        }
        let (m,_)=advance(g,state,&path9(menu[k]),true);
        state=draw(g,m,&mut h.p.w,&mut visit);
    }
    println!("A {} {}",h.calls,h.skipped);
}
