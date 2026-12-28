struct Live7{dp:Engine7,b:u8,t:u8}
struct Run7{
    core:Run5,p:Params7,pre:usize,post:usize,live:Option<Live7>,retired:bool,
}
struct Action7{path:u128,len:u8,m:Move,c:u64,src:usize,n:usize,idx:usize,nodes:u64,ns:u128}
fn gate7(s:State,p:Params7,before:bool,turn:usize)->bool{
    if s.won()||s.x[121]!=0||s.x[CHOICE]==REDRAW||forced_only(&s){return false}
    let (count,life)=proof5::situation(&s);
    if life>p.near{return false}
    if p.gate&1!=0 && turn==1{return false}
    if p.gate&2!=0 && before{
        let kinds=(0..16).filter(|i|s.b>>(8*i)&255>0).count();
        if life+4*count.saturating_sub(1)as u32+2*kinds.saturating_sub(7)as u32>p.near{return false}
    }
    if p.gate&4!=0 && before && life>43{return false}
    true
}
impl Live7{
    fn act(&mut self,g:&Game,s:State,hp:u32,step:usize,src:usize)->Option<Action7>{
        let a=*self.dp.memo.get(&(s,self.b,self.t))?;
        if a.hi==NO7||a.top>=hp{return None}
        let(m,c)=advance(g,s,&[a.a],true);
        println!("K7 {step} {} {} {} {} {} {} {}",self.b,self.t,a.a,a.lo,a.hi,a.top,a.pots);
        self.b-=1;
        if !m.state.won(){self.t-=u8::from(m.turn)}
        Some(Action7{path:a.a as u128,len:1,m,c,src,n:0,idx:0,nodes:0,ns:0})
    }
}
struct Visit7{
    dp:Engine7,band:Summary7,src:usize,phase:u8,exceed:u8,old:Option<Front>,
    old_l:u64,old_policy:u64,initial:u64,known:u64,den:u64,width:usize,ns:u128
}
impl Visit7{
    fn run(g:&Game,s:State,p:Params7,net:&Net,cfg:Config2,old:Option<Front>,hp:u32,step:usize,log:u8)->Self{
        let start=Instant::now();
        let phase=if old.is_some(){1}else{0};
        let allowed=if phase==0{p.pre}else{p.post};
        let mut dp=Engine7::new(allowed,p.atoms,p.style);
        let mut q=old.map(|f|Quote7::new(g,f,p.atoms));
        if let Some(ref mut x)=q{x.price(&mut dp,g,p,allowed*p.share/100)}
        let band=dp.challenge(g,s,p,q.as_mut(),hp,step,phase,log,start);
        let(mut old_l,mut old_policy,mut initial,mut known,mut den,mut width)=(0,0,0,0,0,0);
        let mut src=0;
        if let Some(v)=&mut q{
            initial=v.raw;
            if band.safe(hp)&&v.last<=band.hi{
                v.descend(&mut dp,g,net,cfg,p,band.hi);
            }
            old_l=v.last;old_policy=v.fixed;known=v.known;den=v.d;width=v.mass.len();
            if band.safe(hp)&&band.hi<old_l{src=1}
            else if band.safe(hp)&&band.hi<old_policy{src=5}
            else if band.weak(p.post_ok,hp){src=4}
        }else if band.weak(p.pre_ok,hp){src=3}
        let exceed=if band.hi==NO7{1}else if band.worst>=hp{2}else if src==0{3}else{0};
        let ns=start.elapsed().as_nanos();
        if log>=2&&band.hi<NO7{
            dp.reveal(g,Some((s,band.b,band.t)),log>=3)
        }else if log>=3{dp.reveal(g,None,true)}
        Self{dp,band,src,phase,exceed,old,old_l,old_policy,initial,known,den,width,ns}
    }
    fn record(&self,step:usize,turn:usize,hp:u32,tries:usize){
        let b=self.band;
        let (word,len,c)=self.old.map_or((0,0,0),|f|(f.path,f.len,f.spent));
        self.dp.met(step,self.phase,self.ns);
        println!("J7 {step} {} {} {} {turn} {tries} {word} {len} {c} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {hp}",
           self.phase,self.src,self.exceed,self.initial,self.old_l,self.old_policy,self.known,self.den,self.width,
           b.lo,b.hi,b.worst,b.pots,b.b,b.t,b.first,b.closed,self.dp.m.alt)
    }
    fn install(self)->Live7{
        assert!(self.src!=0&&self.band.hi!=NO7);
        Live7{dp:self.dp,b:self.band.b,t:self.band.t}
    }
}
impl Run7{
    fn read(g:&Game,s:State,x:&mut Tokens)->Self{
        let core=Run5{base:g.clone(),initial:s,gate:0,mode:0,levels:0,attempts:0,tries:0,turn:1,
            live:None,b:0,t:0,consumed:0};
        Self{core,p:Params7::read(x),live:None,pre:0,post:0,retired:false}
    }
    fn pick(&mut self,s:State,hp:u32,net:&Net,cfg:Config2,step:usize,log:u8)->Action7{
        let start=Instant::now();let g=&self.core.base;let turn=self.core.turn;let p=self.p;
        let mut nodes=0;
        if let Some(ref mut live)=self.live{
            if let Some(mut a)=live.act(g,s,hp,step,2){
                self.core.turn+=a.m.turn as usize;a.ns=start.elapsed().as_nanos();return a
            }
            self.retired=true;self.live=None;
            println!("F7 {step} 1")
        }
        let ready=p.pre>0&&p.pre_ok>0&&!self.retired&&self.pre<p.tries&&gate7(s,p,true,turn);
        let mut initial=None;
        let mut suitable=ready;
        if ready&&p.gate&32!=0{
            let q=Search2::new(g,s,net,cfg);
            let node=&q.nodes[0];
            let min=node.acts.iter().map(|a|a.f.spent).min().unwrap();
            suitable=node.free()&&node.price()<=1000.*(min+1)as f64;
            if log>=1{println!("G7 {step} {min} {} {} {}",node.acts.len(),scaled_t(node.price()),suitable as u8)}
            initial=Some(q)
        }
        if suitable{
            self.pre+=1;
            let v=Visit7::run(g,s,p,net,cfg,None,hp,step,log);
            nodes+=v.dp.m.nodes;v.record(step,turn,hp,self.pre);
            if v.src!=0{
                let mut live=v.install();
                let mut a=live.act(g,s,hp,step,3).unwrap();
                self.live=Some(live);a.nodes=nodes;
                self.core.turn+=a.m.turn as usize;a.ns=start.elapsed().as_nanos();return a
            }
        }
        let tick=Instant::now();
        let mut q=initial.unwrap_or_else(||Search2::new(g,s,net,cfg));
        q.branch2();
        let f=q.commit();let orig=tick.elapsed().as_nanos();
        let r=&q.nodes[0];let idx=r.win;let n=r.acts.len();
        if log>=1{
            println!("E7 {step} {idx} {n} {} {} {} {} {orig} {} {} {} {} {} {}",
              f.path,f.len,f.spent,scaled_t(r.price()),q.z.fuel,q.nodes.len(),q.z.menus,q.z.commits,cfg.fuel,cfg.depth)
        }
        if log>=2{root4(&q,step,&[])}
        if p.post>0&&!self.retired&&self.post<p.tries&&gate7(s,p,false,turn)
            &&(r.free()||p.gate&8!=0)&&(!f.m.state.won()||f.spent>0)&&(r.price()>0.00001||p.gate&16!=0){
            let mut vpar=p;
            let extra=(r.price()-f.spent as f64*1000.).max(0.);
            if p.gate&64!=0 && extra>3000.{vpar.post=0}
            if p.gate&128!=0 && vpar.post>0{
                let (_,_,gap)=r.order();
                let (_,life)=proof5::situation(&s);
                if extra>6000. || (life>55 && extra>2100.){vpar.post=0}
                else if extra>3000. || life>48 || (gap>2600.&&f.spent==0){
                    vpar.post=(vpar.post/8).max(180);vpar.target=1;vpar.depth=vpar.depth.min(2);
                }else if extra<=1000.001 && f.spent==0{
                    vpar.post=(vpar.post/2).max(180);vpar.target=3;
                }
                if log>=1{println!("D7 {step} {} {} {} {life} {}",scaled_t(extra),scaled_t(gap),vpar.post,vpar.target)}
            }
            if vpar.post>0{
            self.post+=1;
            let v=Visit7::run(g,s,vpar,net,cfg,Some(f),hp,step,log);
            nodes+=v.dp.m.nodes;v.record(step,turn,hp,self.post);
            if v.src!=0{
                let kind=v.src;
                let mut live=v.install();let mut pick=live.act(g,s,hp,step,kind).unwrap();
                self.live=Some(live);pick.nodes=nodes;pick.idx=idx;pick.n=n;
                self.core.turn+=pick.m.turn as usize;pick.ns=start.elapsed().as_nanos();return pick
            }
            }
        }
        self.core.turn+=f.m.turn as usize;
        Action7{path:f.path,len:f.len,m:f.m,c:f.spent.into(),src:0,n,idx,nodes,ns:start.elapsed().as_nanos()}
    }
}
