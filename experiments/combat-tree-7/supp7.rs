// Fast constructive zero certificates for a single public menu. Success
// supplies a fully replayable Front, failure supplies NO lower bound.
#[derive(Default)]
struct Inline7{
    probes:u64,edges:u64,nodes:u64,hits:u64,charged:u64,proofs:u64,first:u64,novel:u64,
    denied:u64,opened:u64,replayed:u64,limit:u64,ns:u128,
}
struct Small7{
    left:u64,edges:u64,nodes:u64,skip:HashMap<State,u8>,hits:u64,
}
impl Small7{
    fn kill(&mut self,g:&Game,s:State,b:u8)->Option<Front>{
        if b==0||self.left==0||s.won()||s.x[121]!=0||s.x[CHOICE]==REDRAW{return None}
        if self.skip.get(&s).is_some_and(|&n|n>=b){self.hits+=1;return None}
        self.skip.insert(s,b);
        self.nodes+=1;
        let view=generation_view(g,&s).ok()?;
        let here=view.as_ref().unwrap_or(g);
        let mut a=[0;96];let n=legal(here,s,&mut a);
        let mut more=Vec::with_capacity(n);
        for &u in a[..n].iter(){
            if doses7(u)!=0{continue}
            if self.left==0{break}
            self.left-=1;self.edges+=1;
            let m=play(here,s,u);
            if m.cost!=0{continue}
            if m.state.won()&&!loss(&m.state){return Some(short_front(m,u))}
            if b<=1||stop_at(&m){continue}
            more.push((proof5::situation(&m.state).1,Reverse(m.state.x[18]),u,m.state))
        }
        more.sort_unstable_by_key(|t|(t.0,t.1,t.2));
        for (_,_,u,y)in more{
            if self.left==0{break}
            if let Some(mut f)=self.kill(g,y,b-1){
                f.path=(f.path<<8)|u as u128;f.len+=1;return Some(f)
            }
        }
        None
    }
}
impl Search2<'_>{
    fn attempt7(&mut self,id:usize,root:bool,after:bool)->Option<Front>{
        let opts=self.cfg.flags>>16;
        if opts&1==0 || (opts&2==0 && root) || (opts&4!=0)!=after{return None}
        let g=self.data.p.game;let s=self.states[id].s;
        if s.x[121]!=0 || s.x[CHOICE]==REDRAW || s.won(){return None}
        let cap=if opts&32!=0{1000}else if opts&16!=0{180}else{45};
        let free=if opts&128!=0{72000}else{10500};
        if self.inline7.edges>=free&&!root{self.inline7.limit+=1;return None}
        let (_,h)=proof5::situation(&s);
        if h>if opts&64!=0{58}else{32} && !root{return None}
        let start=Instant::now();
        let mut find=Small7{left:if root{cap.max(1600)}else{cap},edges:0,nodes:0,skip:HashMap::default(),hits:0};
        let result=find.kill(g,s,12);
        let m=&mut self.inline7;
        m.probes+=1;m.nodes+=find.nodes;m.edges+=find.edges;m.hits+=find.hits;
        let bill=170+find.edges*580+find.nodes*170;
        if opts&256==0{self.z.fuel+=bill;m.charged+=bill}
        if let Some(f)=result{
            let (final_state,c)=advance(g,s,&f.path.to_le_bytes()[..f.len as usize],true);
            assert!(final_state.state.won()&&final_state.state==f.m.state&&c==0);
            m.proofs+=1;m.first+=root as u64;
            if after{m.novel+=1}
            if opts&512!=0{
                println!("I7 {id} {} {} {} {} {} {}",root as u8,after as u8,f.path,f.len,find.edges,write_state(s))
            }
        }
        m.ns+=start.elapsed().as_nanos();
        // Cost-only control: search and charge the same proof attempt,
        // then discard the result so that only work allocation can change.
        if self.cfg.flags&32768!=0{None}else{result}
    }
    // Do not let an unproved hand inherit a zero witness from a
    // representative. A failed transfer goes through its own menu.
    fn guard7(&mut self,id:usize,rep:usize)->Option<usize>{
        if id==rep{return Some(id)}
        if self.states[id].rated!=NIL{return Some(id)}
        let k=self.price_list(rep,false)?;
        let Some(a)=self.menus[k].iter().find(|v|v.f.m.state.won()&&v.f.spent==0&&!loss(&v.f.m.state))else{
            return Some(rep)
        };
        let f=a.f;
        let mut n=0;
        let yes=replay_free(self.data.p.game,self.states[id].s,f,&mut n);
        self.z.fuel+=280+490*n;
        let m=&mut self.inline7;
        if let Some(p)=yes{
            self.states[id].rated=self.menus.len();self.menus.push(vec![Rate{f:p,b:0.}]);
            self.z.leaves+=1;m.replayed+=1;
        }else{m.denied+=1;m.opened+=1}
        Some(id)
    }
    fn stats7(&self,step:usize,ns:u128){
        let m=&self.inline7;let r=&self.nodes[0];
        println!("Z7 {step} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {ns} {} {} {}",
          m.probes,m.edges,m.nodes,m.hits,m.charged,m.proofs,m.first,m.novel,m.denied,m.opened,m.replayed,m.limit,m.ns,
          self.z.fuel,self.z.menus,self.z.commits,self.z.leaves,self.z.miss,scaled_t(r.price()),r.win,r.acts.len())
    }
}
fn supp7(g:&Game,initial:State,net:&Net,x:&mut Tokens){
    let cfg=Config2::read(x);let mut rng=stream(0,num(x),0);
    let single:u8=num(x);let mut s=if single>0{read_state(x)}else{initial};
    let(mut fee,mut doses,mut turn)=(0,0,1);let mut w=Work::default();
    for step in 0..128{
        if s.won()||telegraph(g,&s).0>170{break}
        let st=Instant::now();
        let mut tree=Search2::new(g,s,net,cfg);tree.branch2();let f=tree.commit();
        let ns=st.elapsed().as_nanos();tree.stats7(step,ns);
        let u=Action7{m:f.m,path:f.path,len:f.len,c:f.spent as u64,src:0,idx:tree.nodes[0].win,
            n:tree.nodes[0].acts.len(),nodes:tree.inline7.nodes,ns};
        if single>0{root4(&tree,step,&[]);line7(step,turn,s,&u,0);break}
        fee+=f.spent;
        doses+=f.path.to_le_bytes()[..f.len as usize].iter().map(|&a|u32::from(consumed7(a))).sum::<u32>();
        let next=draw(g,f.m,&mut w,&mut rng);
        line7(step,turn,s,&u,code10(next));s=next;turn+=f.m.turn as usize;
    }
    println!("B {fee} {} {} {doses}",s.won()as u8,code10(s))
}
