// Explicit chance trees. All money inside the tree is in milli-HP.
// Menu cache values are immutable and never include a policy or backed-up price.
#[derive(Clone,Copy)]
struct AtomT {s:State,p:f64,fee:f64,turn:f64,events:f64,forced:f64,single:f64}
impl AtomT{
    fn step(self,f:Front,s:State,p:f64,first:bool)->Self{
        let force=!first && forced_only(&self.s);
        Self{s,p:p*self.p,fee:self.fee+if first{0.}else{f.spent as f64*1000.},
             turn:self.turn+u8::from(f.m.turn) as f64,events:self.events+u8::from(f.m.draw>0||f.m.state.x[FORK]!=0) as f64,
             forced:self.forced+u8::from(force) as f64,single:self.single+u8::from(!first&&!force) as f64}
    }
}
fn merge_t(v:&mut Vec<AtomT>,a:AtomT){
    if let Some(x)=v.iter_mut().find(|t|t.s==a.s){
        let combine=|b:f64,c:f64|(x.p*b+a.p*c)/(x.p+a.p);
        x.fee=combine(x.fee,a.fee);x.turn=combine(x.turn,a.turn);
        x.events=combine(x.events,a.events);x.forced=combine(x.forced,a.forced);
        x.single=combine(x.single,a.single);x.p+=a.p;
    }else{v.push(a)}
}
struct ArmT{f:Front,base:f64,v:f64,kind:u8,children:Vec<(AtomT,Option<usize>)>}
struct VertexT{s:State,level:usize,reach:f64,parent:Option<(usize,usize)>,root:usize,acts:Vec<ArmT>,win:usize}
impl VertexT{
    fn min(&self)->f64{self.acts[self.win].v}
}
#[derive(Default)]
struct MeterT{gen:u128,law:u128,back:u128,order:u128,hit:u64,exact:u64,sampled:u64,unique:u64,opens:[usize;3],quota:usize,abort:u8}
struct TreeT<'g>{
    t:Data10<'g>,nodes:Vec<VertexT>,cached:HashMap<State,Vec<(Front,i64)>>,use_cache:bool,
    nr:usize,ni:usize,width:usize,fixed:bool,log:bool,z:MeterT
}
fn scaled_t(x:f64)->i64{(x*1e6).round() as i64}
impl TreeT<'_>{
    fn menu(&mut self,s:State,root:bool)->Option<Vec<(Front,i64)>>{
        if !root && self.use_cache{
            if let Some(rows)=self.cached.get(&s){self.z.hit+=1;return Some(rows.clone())}
        }
        if telegraph(self.t.p.game,&s).0>170{return None}
        let t=Instant::now();
        let menu=inventory(&mut self.t.p,s,if root{11}else{self.width-1},180)?;
        self.z.gen+=t.elapsed().as_nanos();
        let free=menu.len()>1&&!forced_only(&s);
        let priced:Vec<_>=menu.into_iter().map(|f|(f,if free{self.t.price(f)}else{i64::from(f.spent)*1000})).collect();
        if !root && self.use_cache && self.cached.len()<15000{self.cached.insert(s,priced.clone());}
        Some(priced)
    }
    fn vertex(&mut self,s:State,parent:Option<(usize,usize)>,reach:f64)->Option<usize>{
        if self.nodes.len()>22000{return None}
        let (level,root)=match parent{None=>(0,0),Some((i,j))=>(1+self.nodes[i].level,if i==0{j}else{self.nodes[i].root})};
        let menu=self.menu(s,parent.is_none())?;
        let win=if level>0&&self.fixed{0}else{(0..menu.len()).min_by_key(|&k|menu[k].1).unwrap()};
        let acts=menu.into_iter().map(|(f,v)|ArmT{f,base:v as f64,v:v as f64,kind:if f.m.state.won(){3}else{0},children:vec![]}).collect();
        let ix=self.nodes.len();
        self.nodes.push(VertexT{s,level,reach,parent,root,acts,win});
        Some(ix)
    }
    fn free(&mut self,s:State)->Option<Option<Front>>{
        if s.won(){return Some(None)}
        let m=self.menu(s,false)?;
        Some(if m.len()==1||forced_only(&s){Some(m[0].0)}else{None})
    }
    // Try the full grouped law first. A budget failure discards the whole
    // trial. The fallback samples unit mass starting at the original boundary.
    fn law(&mut self,i:usize,f:Front)->Option<(Vec<AtomT>,u8)>{
        let x=&self.nodes[i];
        let n=if i==0{self.nr}else{self.ni};
        let seed=0x38164911+0x659*x.level as u64;
        let a=AtomT{s:x.s,p:1.,fee:0.,turn:0.,events:0.,forced:0.,single:0.};
        let g=self.t.p.game;
        let mut pending=vec![(a,f,0)];let mut out=vec![];
        let mut small=true;
        while let Some((row,h,k))=pending.pop(){
            if k>=32{return None}
            if generation_mass(&h.m).is_some_and(|v|v>n as u64){small=false;break}
            let now=Instant::now();
            let (den,v)=branches(g,h.m,false);
            self.z.law+=now.elapsed().as_nanos();
            assert!(den>0);assert_eq!(v.iter().map(|z|z.1).sum::<u64>(),den);
            let mut part=vec![];
            for (s,w) in v{
                if w==0{continue}
                merge_t(&mut part,row.step(h,s,w as f64/den as f64,k==0));
                if part.len()>n {small=false;break}
            }
            if !small || pending.len()+part.len()+out.len()>n{small=false;break}
            for b in part{
                if let Some(next)=self.free(b.s)?{pending.push((b,next,k+1))}else{merge_t(&mut out,b)}
            }
        }
        if !small{
            out.clear();
            for j in 0..n{
                let mut r=stream(j as u64,seed,12);
                let mut row=a; row.p=1./n as f64;
                let mut h=f;
                for k in 0..=32{
                    if k==32{return None}
                    let now=Instant::now();
                    let s=draw(g,h.m,&mut self.t.p.w,&mut r);
                    self.z.law+=now.elapsed().as_nanos();
                    row=row.step(h,s,1.,k==0);
                    if let Some(next)=self.free(s)?{h=next}else{merge_t(&mut out,row);break}
                }
            }
        }
        assert!((out.iter().map(|v|v.p).sum::<f64>()-1.).abs()<1e-10);
        Some((out,if small{1}else{2}))
    }
    fn backup(&mut self,mut i:usize,mut j:usize){
        let t=Instant::now();
        loop{
            let z=&self.nodes[i].acts[j];
            let mut v=z.f.spent as f64*1000.;
            for (a,h) in &z.children{
                v+=a.p*(a.fee+h.map_or(0.,|k|self.nodes[k].min()));
            }
            let x=&mut self.nodes[i];
            x.acts[j].v=v;
            x.win=0;
            if i==0||!self.fixed{
                for (idx,q) in x.acts.iter().enumerate(){
                    if q.v<x.acts[x.win].v-1e-8{x.win=idx}
                }
            }
            match x.parent{None=>break,Some((p,k))=>{i=p;j=k}}
        }
        self.z.back+=t.elapsed().as_nanos();
    }
    fn expand(&mut self,i:usize,j:usize)->Option<()>{
        let x=&self.nodes[i];
        assert_eq!(x.acts[j].kind,0);
        let (f,reach,level)=(x.acts[j].f,x.reach,x.level);
        let (v,kind)=self.law(i,f)?;
        let mut branches=vec![];
        for a in v{
            let child=if a.s.won(){None}else{Some(self.vertex(a.s,Some((i,j)),reach*a.p)?)};
            branches.push((a,child));
        }
        self.z.opens[level]+=1;
        self.z.unique+=branches.len() as u64;
        if kind==1{self.z.exact+=1}else{self.z.sampled+=1}
        let x=&mut self.nodes[i].acts[j];
        x.children=branches;x.kind=kind;
        self.backup(i,j);
        if self.log{println!("U {i} {j} {} {}",self.nodes[0].win,scaled_t(self.nodes[0].min()))}
        Some(())
    }
    fn queue(&self,l:usize)->Vec<(usize,usize)>{
        let mut v=vec![];
        for (i,x) in self.nodes.iter().enumerate(){
            if x.level!=l{continue}
            for (j,a) in x.acts.iter().enumerate(){
                if a.kind==0 && (!self.fixed||i==0||j==0){v.push((i,j))}
            }
        }
        v
    }
    fn score(&self,i:usize,j:usize)->i64{
        let x=&self.nodes[i];let a=&x.acts[j];
        let top=&self.nodes[0];
        let gap=(top.acts[x.root].v-top.min()).max(0.)/1000.;
        let slack=(a.v-x.min()).max(0.)/1000.;
        let cost=if a.f.m.draw<=1 && a.f.m.state.x[FORK]==0{1.}else{1.6};
        let swing=1.+((a.base/7000.).min(1.5));
        let d=if x.level==1{1.}else{0.48};
        scaled_t(d*x.reach*swing/((1.+gap/2.)*(1.+slack/2.)*cost))
    }
    fn snapshot(&self,d:usize){
        let x=&self.nodes[0];
        print!("S {d} {}",x.win);
        for a in &x.acts{print!(" {}",scaled_t(a.v))}
        println!()
    }
    fn search(&mut self,mode:&str,frac:usize,depth:usize)->Option<()>{
        if self.log{self.snapshot(0)}
        let iterative=matches!(mode,"A"|"X"|"V");
        if depth==0{return Some(())}
        for l in 0..if iterative{depth}else{1}{
            let mut v=self.queue(l);
            if mode=="V"{v.reverse()}
            for (i,j) in v {self.expand(i,j)?;}
            if self.log{self.snapshot(l+1)}
        }
        if iterative{return Some(())}
        let t=Instant::now();
        let mut v=self.queue(1);
        let quota=(v.len()*frac+50)/100;
        self.z.quota=quota;
        let mut turn=vec![0;self.nodes[0].acts.len()];
        let mut heap=std::collections::BinaryHeap::new();
        let mut fill=|i:usize,j:usize,tr:&Self,h:&mut std::collections::BinaryHeap<_>|{
            let k=tr.nodes[i].root;
            let priority=if mode=="R"{turn[k]+=1;-(turn[k] as i64)}else{tr.score(i,j)};
            h.push((priority,std::cmp::Reverse((i,j))));
        };
        for (i,j) in v.drain(..){fill(i,j,self,&mut heap)}
        self.z.order+=t.elapsed().as_nanos();
        for _ in 0..quota{
            let Some((_,std::cmp::Reverse((i,j))))=heap.pop() else{break};
            let start=self.nodes.len();
            self.expand(i,j)?;
            let t=Instant::now();
            if depth>2 && self.nodes[i].level==1{
                for k in start..self.nodes.len(){
                    for a in 0..self.nodes[k].acts.len(){
                        if self.nodes[k].acts[a].kind==0{fill(k,a,self,&mut heap)}
                    }
                }
            }
            self.z.order+=t.elapsed().as_nanos();
        }
        if self.log{self.snapshot(4)}
        Some(())
    }
}

fn replay_t(tree:&mut TreeT,front:Front,e2:bool,n:u64,salt:u64,z:&Data10){
    let g=tree.t.p.game;
    let mut student=setup(g,tree.nodes[0].s,tree.t.net,true);
    for i in 0..n{
        let simple=suffix(&mut student,front,i,salt);
        let mut r=stream(i,salt,12);
        let mut cost=0i64;let mut curr=front;let mut link=Some((0,tree.nodes[0].win));
        let mut left=if e2{2}else{0};
        let mut hit=0;let mut misses=0;let mut done=false;
        for _ in 0..=96{
            cost+=i64::from(curr.spent);
            let state=draw(g,curr.m,&mut student.p.w,&mut r);
            if state.won(){done=true;break}
            if telegraph(g,&state).0>170{break}
            let mut use_g=true;
            if e2 && left>0{
                let Some(m)=inventory(&mut student.p,state,2,180) else{break};
                if m.len()==1||forced_only(&state){curr=m[0];continue}
                if let Some(&action)=z.plan.get(&(state,left)){curr=action;hit+=1;left-=1;continue}
                misses+=1;left=0;
            }else if !e2{
                if let Some((k,j))=link{
                    let a=&tree.nodes[k].acts[j];
                    if a.kind==1||a.kind==2{
                        let Some(m)=inventory(&mut student.p,state,tree.width-1,180) else{break};
                        if m.len()==1||forced_only(&state){curr=m[0];continue}
                        if let Some(q)=a.children.iter().find(|(b,_)|b.s==state).and_then(|v|v.1){
                            let x=&tree.nodes[q];curr=x.acts[x.win].f;hit+=1;link=Some((q,x.win));use_g=false;
                        }else{misses+=1;link=None}
                    }else{link=None}
                }
            }
            if use_g{let Some(action)=student.default(state) else{break};curr=action;}
        }
        let first=simple.map_or(-1,|x|x+i64::from(front.spent));
        println!("Y {i} {first} {} {hit} {misses}",if done{cost}else{-1});
    }
}
fn forest(g:&Game,initial:State,net:&Net,cmd:&str,x:&mut Tokens){
    let mode=x.next().unwrap();
    let nr=num(x);let ni=num(x);let width=num(x);let depth=num(x);let frac=num(x);
    let flags:u8=num(x);let salt:u64=num(x);let count:u64=num(x);
    let mut s=if cmd=="branch"{read_state(x)}else{initial};
    let mut outer=stream(0,salt,0);
    let mut work=Work::default();
    let mut paid=0u64;
    for _ in 0..if cmd=="forest"{96}else{1}{
        if s.won()||telegraph(g,&s).0>170{break}
        let at=Instant::now();
        let mut q=TreeT{t:setup(g,s,net,false),nodes:vec![],cached:HashMap::default(),use_cache:flags&2==0,
           nr,ni,width,fixed:mode=="X",log:flags&1!=0,z:MeterT::default()};
        q.vertex(s,None,1.).unwrap();
        let auto=q.nodes[0].acts.len()>1 && !forced_only(&s);
        let mut old=setup(g,s,net,false);
        if auto && mode=="E2"{
            let mut best=i64::MAX;
            for (j,a) in q.nodes[0].acts.iter_mut().enumerate(){
                let y=(0..24).map(|i|old.cost(a.f,2,i,0x625207,true)).sum::<i64>();
                a.v=y as f64/24.;
                if y<best{best=y;}
                let _=j;
            }
            q.nodes[0].win=q.nodes[0].acts.iter().position(|a|a.v==best as f64/24.).unwrap();
            if old.stats.cuts>0{q.nodes[0].win=0;q.z.abort=2}
        }else if auto{
            let direct=q.nodes[0].win;
            if q.search(mode,frac,depth).is_none(){q.nodes[0].win=direct;q.z.abort=1}
        }
        let root=&q.nodes[0];let j=root.win;
        let a=&root.acts[j];let f=a.f;let z=&q.z;
        let total=at.elapsed().as_nanos();
        let mut line=String::from("D");use std::fmt::Write as _;
        for k in [code10(s) as u128,root.acts.len() as u128,j as u128,f.path,f.len as u128,f.spent as u128,f.m.draw as u128,
            f.m.turn as u128,auto as u128,scaled_t(if z.abort==1{a.base}else{a.v}) as u128,total,z.gen,z.law,q.t.stats.net_ns,z.back,z.order,
            q.t.p.w.trunc as u128,q.t.p.w.edges as u128,q.t.stats.net_calls as u128,z.hit as u128,q.nodes.len() as u128,
            z.exact as u128,z.sampled as u128,z.unique as u128,z.opens[0] as u128,z.opens[1] as u128,z.opens[2] as u128,
            z.quota as u128,z.abort as u128,old.stats.cuts as u128]{write!(&mut line," {k}").unwrap();}
        println!("{line}");
        if cmd!="forest"{
            for (i,v) in q.nodes.iter().enumerate(){
                if i>0&&flags&4==0{break}
                println!("N {i} {} {} {} {}",v.level,v.win,code10(v.s),scaled_t(v.reach));
                if flags&8!=0{println!("P {i} {}",write_state(v.s))}
                for (idx,b) in v.acts.iter().enumerate(){
                    println!("F {i} {idx} {} {} {} {} {} {} {} {} {}",b.f.path,b.f.len,b.f.spent,b.f.m.draw,b.f.m.turn as u8,
                           b.f.m.state.won() as u8,scaled_t(b.base),b.kind,scaled_t(b.v));
                    for (y,child) in &b.children{
                        println!("O {i} {idx} {} {} {} {} {} {} {} {}",
                            child.map_or(-1,|k|k as i64),code10(y.s),scaled_t(y.p*1e6),scaled_t(y.fee),
                            scaled_t(y.turn),scaled_t(y.events),scaled_t(y.forced),scaled_t(y.single));
                    }
                }
            }
            if count>0 && q.z.abort==0{replay_t(&mut q,f,mode=="E2",count,salt,&old)}
            return
        }
        paid+=f.spent as u64;s=draw(g,f.m,&mut work,&mut outer);
    }
    println!("B {paid} {} {}",s.won() as u8,code10(s));
}
