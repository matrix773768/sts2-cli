// Controller sees one public observation at a time. The executor owns the RNG.
struct Run5 {
    base:Game, initial:State, gate:u8, mode:u8, levels:usize, attempts:usize,
    tries:usize, turn:usize, live:Option<proof5::Stage>, b:u8, t:u8, consumed:u64,
}
struct Pick5{path:u128,len:u8,m:Move,c:u64,source:u8,msk:u8,w:usize,n:usize,ns:u128,width:usize}
impl Run5 {
    fn read(g:&Game,initial:State,x:&mut Tokens)->Self{
        let(gate,mode,levels,attempts)=(num(x),num(x),num(x),num(x));
        assert!(gate<3&&mode<3&&levels<=6&&attempts<=6&&SCHEMA=="combat-math/6/v0.113.0");
        Self{base:g.clone(),initial,gate,mode,levels,attempts,tries:0,turn:1,live:None,b:0,t:0,consumed:0}
    }
    fn agrees(&self,g:&Game,s:State)->bool{
        let a=&self.base;
        s==self.initial&&g.enemy==a.enemy&&g.n==a.n&&g.cards==a.cards&&g.strikes==a.strikes&&
             g.razor==a.razor&&g.plus==a.plus&&g.bins==a.bins
    }
    fn trigger(&self,s:State)->u8{
        if self.turn<2||forced_only(&s)||s.won(){return 0}
        if proof5::actions(&self.base,s).map_or(0,|v|v.len())<2{return 0}
        let(count,hp)=proof5::situation(&s);
        let mix=(0..16).filter(|i|(s.b>>(8*i))&255>0).count();
        let score=hp+5*count.saturating_sub(1)as u32+2*mix.saturating_sub(6)as u32;
        u8::from(count==1)+2*u8::from(score<=36)+4
    }
    fn choose(&mut self,s:State,hp:u32,net:&Net,cfg:Config2,step:usize)->Pick5{
        let start=Instant::now();
        let g=&self.base;
        let msk=if self.live.is_none(){self.trigger(s)}else{0};
        let mut source=0;
        if msk&(1<<self.gate)!=0 && self.mode!=0 && self.tries<self.attempts{
            self.tries+=1;
            let gap=if self.mode==1{0}else{proof5::Q/4};
            let req=proof5::Request::run(g,s,self.levels,gap,step,0);
            self.consumed+=req.nodes;
            let worst=req.policy.as_ref().map_or(0,|p|p.memo[&p.root].worst);
            let reason=if self.levels==0{1}else if s.x[121]!=0{2}
                else if req.hi==proof5::INF{3}else if !req.accepted(gap){4}else if worst>=hp{5}else{0};
            if reason==0{
                self.live=req.policy;
                let k=self.live.as_ref().unwrap().root;
                self.b=k.1;self.t=k.2;source=1
            }
            println!("J {step} {} {reason} {} {} {} {worst} {} {} {} {}",self.tries,req.lo,req.hi,
              req.first as u8,req.nodes,self.consumed,req.selected,start.elapsed().as_nanos());
        }
        if let Some(p)=&self.live{
            if let Some(q)=p.memo.get(&(s,self.b,self.t)).filter(|z|z.hi<proof5::INF&&z.worst<hp){
                let (m,c)=advance(g,s,&[q.a],true);
                if source==0{source=2}
                println!("K {step} {} {} {} {} {} {} {} {}",self.b,self.t,q.lo,q.hi,q.worst,q.chance as u8,q.crosses as u8,q.width);
                self.b-=1;
                // A terminal action can transition turns without a continuation.
                if !m.state.won(){self.t-=u8::from(m.turn)}
                self.turn+=m.turn as usize;
                return Pick5{path:q.a.into(),len:1,m,c,source,msk,w:0,n:0,ns:start.elapsed().as_nanos(),width:q.width}
            }
            self.live=None;self.tries=self.attempts;source=3
        }
        let mut q=Search2::new(g,s,net,cfg);
        q.branch2();
        let r=&q.nodes[0];let f=q.commit();
        self.turn+=f.m.turn as usize;
        Pick5{path:f.path,len:f.len,m:f.m,c:u64::from(f.spent),source,msk,w:r.win,n:r.acts.len(),
              ns:start.elapsed().as_nanos(),width:0}
    }
}
fn print5(j:usize,turn:usize,s:State,z:&Pick5,after:u64){
    println!("T {j} {} {} {} {} {} {} {turn} {} {} {} {} {} {} {} {} {after} {}",
       z.path,z.len,z.c,z.source,z.msk,z.ns,z.w,z.n,z.width,z.m.turn as u8,z.m.draw,z.m.state.x[FORK],
       code10(s),code10(z.m.state),z.m.state.won() as u8)
}
fn end5(g:&Game,initial:State,net:&Net,x:&mut Tokens){
    let cfg=Config2::read(x);
    let mut run=Run5::read(g,initial,x);
    let mut ar=stream(0,num(x),0);
    let mut w=Work::default();
    let(mut s,mut paid,mut drinks)=(initial,0u64,0usize);
    for j in 0..128{
        if s.won()||telegraph(g,&s).0>170{break}
        let turn=run.turn;
        let z=run.choose(s,u32::MAX,net,cfg,j);
        paid+=z.c;drinks+=doses4(z.path,z.len);
        let v=draw(g,z.m,&mut w,&mut ar);
        print5(j,turn,s,&z,code10(v));s=v;
    }
    println!("B {paid} {} {} {drinks}",s.won()as u8,code10(s))
}
fn live5(g:&Game,initial:State,net:&Net,x:&mut Tokens,current:&mut Option<Run5>){
    let cfg=Config2::read(x);
    let j:usize=num(x);
    if j==0{*current=Some(Run5::read(g,initial,x))}
    let run=current.as_mut().unwrap();
    assert!(run.agrees(g,initial));
    let hp:u32=num(x);let s=read_state(x);let turn=run.turn;
    let z=run.choose(s,hp,net,cfg,j);
    print5(j,turn,s,&z,0)
}
fn probe5(g:&Game,x:&mut Tokens){
    let s=read_state(x);
    let q=proof5::Request::run(g,s,num(x),0,0,num(x));
    println!("O {} {} {} {} {} {} {}",proof5::Q,q.lo,q.hi,q.first as u8,q.nodes,q.selected,s.x[121])
}
