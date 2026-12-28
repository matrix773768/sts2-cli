// Probability kernel. Public states are interned before any optional menu
// request. The map is local to one root with immutable game, network and
// information set. Its key includes all public memory and pending events.
const NIL:usize=usize::MAX;
const NST:usize=140_000;
const NODES2:usize=115_000;
const ROWS2:usize=480_000;
#[derive(Copy,Clone,Default)]
struct Trace2 {
    via:f64,turn:f64,event:f64,rule:f64,policy:f64,cross:f64,heavy:f64,shuffle:f64,phase:f64
}
impl Trace2{
    fn fold(&mut self,other:Self,w:f64){
        macro_rules! join {($($f:ident),*)=>{$(self.$f+=(other.$f-self.$f)*w;)*}}
        join!(via,turn,event,rule,policy,cross,heavy,shuffle,phase);
    }
    fn go(mut self,g:&Game,s:&State,f:Front,u:&State,c:u8)->Self{
        let m=&f.m;
        if c!=0{self.via+=f.spent as f64*1000.;}
        if c==1{self.rule+=1.}
        if c==2{self.policy+=1.}
        if m.turn{
            self.turn+=1.;
            let attack=m.incoming;
            if attack>0{self.cross+=1.}
            if attack>=14{self.heavy+=1.}
        }
        if m.draw>0||m.state.x[FORK]!=0{self.event+=1.}
        if plain_shuffle(m){self.shuffle+=1.}
        if match g.enemy{
            123=>s.x[66]!=0 && u.x[66]==0,
            128=>s.x[12]<2 && u.x[12]>=2,
            201=>s.x[376]>0 && u.x[376]==0,
            202=>s.x[2]>0 && u.x[2]==0,
            203=>(s.x[379]==0)!=(u.x[379]==0),
            204=>s.x[12]<3 && u.x[12]>=3,
            205=>s.x[378]>0 && u.x[378]==0,
            206=>s.x[12]<6 && u.x[12]>=6,
            _=>false,
        }{self.phase+=1.}
        self
    }
}
#[derive(Clone,Copy)]
struct Outcome{ id:usize,p:f64,t:Trace2 }
#[derive(Default)]
struct Watch2{
    fuel:u64,gen:u128,law:u128,prep:u128,back:u128,order:u128,group_ns:u128,first:u128,
    raw:usize,joins:usize,identities:usize,menu_hits:usize,menus:usize,ready:usize,
    hard:usize,forced:usize,fixed:usize,commits:usize,miss:usize,abort:usize,attempt:usize,
    atom:usize,opened:[usize;8],built:usize,estimates:usize,reopen:usize,done:usize,swaps:usize,
    distant:usize,core:usize,leaves:usize,
    pushes:u64,pops:u64,ignored:u64,open_cost:u64,split_cost:u64,up_cost:u64,extra:u64,delayed:u64,signals:u64,pool:u64,
}
#[derive(Clone,Copy)]
struct Rate {f:Front,b:f64}
struct Public2 {
    s:State,
    route:u8,    // 0 unknown, 1 rule-only, 2 policy-only, 3 needs a quote
    next:usize,
    rated:usize,wave:u64,dest:u64,
}
impl Search2<'_>{
    fn can(&mut self)->Option<()>{
        let k=if self.stop>0 && self.z.fuel>=self.stop{1}
            else if self.states.len()>NST||self.nodes.len()>NODES2||self.z.raw>ROWS2||self.z.leaves>400_000{2}
            else if self.z.menus>=self.cfg.safety{3}
            else{0};
        if k!=0{self.z.miss=k;None}else{Some(())}
    }
    fn intern(&mut self,s:State)->usize{
        let (j,h)=match self.key.find(&s,&self.states){
            Ok(id)=>{self.z.identities+=1;return id}
            Err(slot)=>slot
        };
        let id=self.states.len();
        assert!(id<(1<<22)-1);
        self.key.slots[j]=h|(id+1)as u64;
        self.states.push(Public2{s,route:0,next:NIL,rated:NIL,wave:0,dest:0});
        id
    }
    fn price_list(&mut self,id:usize,root:bool)->Option<usize>{
        if self.states[id].rated!=NIL{
            self.z.menu_hits+=1;return Some(self.states[id].rated)
        }
        if !root{self.can()?;}
        let s=self.states[id].s;
        if !root && telegraph(self.data.p.game,&s).0>170{self.z.miss=4;return None}
        let at=Instant::now();
        let a=self.data.p.w.edges;let b=self.por.edges;let c=self.por.subsets;
        let exact=root || self.cfg.por==0;
        let menu=if exact{
            inventory(&mut self.data.p,s,if root{11}else{2},180)
        }else{blend(&mut self.data.p,s,self.cfg.por,&mut self.por)};
        let Some(menu)=menu else{self.z.miss=5;return None};
        let menu=if root&&self.cfg.mode>=5{slate(self.data.p.game,s,menu,&mut self.por)}else{menu};
        if root{self.z.first=at.elapsed().as_nanos()}
        let gen=at.elapsed().as_nanos();
        self.z.gen+=gen;self.z.menus+=1;
        let count=self.data.stats.net_calls;
        let skip=exact && (menu.len()==1||forced_only(&s));
        let grades=menu.into_iter().map(|f|{
            let b=if skip{f.spent as f64*1000.}else{self.bill(f)};
            Rate{f,b}
        }).collect::<Vec<_>>();
        // Deterministic cost surrogate in relative work units. Never rank
        // by completion time. Wall clocks are collected on the outside.
        self.z.fuel+=800+(self.data.p.w.edges-a)*620+(self.por.edges-b)*495+
            (self.por.subsets-c)*40+1150*(self.data.stats.net_calls-count) as u64;
        let j=self.menus.len();
        self.z.leaves+=grades.len();
        self.menus.push(grades);
        self.states[id].rated=j;
        Some(j)
    }
    fn route(&mut self,id:usize)->Option<u8>{
        let known=self.states[id].route;
        if known>0{return Some(known)}
        let s=self.states[id].s;
        if s.won(){self.states[id].route=4;return Some(4)}
        let g=self.data.p.game;
        let view=generation_view(g,&s).ok()?;
        let game=view.as_ref().unwrap_or(g);
        let mut actions=[0;96];let n=legal(game,s,&mut actions);
        if n==0{self.z.miss=5;return None}
        let only=forced_only(&s)||n==1;
        let mut follow=None;
        if self.cfg.por==0{
            // A requires the historical availability test, even if the
            // proposer just happens to retain only one candidate.
            let j=self.price_list(id,false)?;
            let v=&self.menus[j];
            if v.len()==1 || forced_only(&s) {follow=Some(v[0].f)}
        }else{
            // In B only a proved single legal action, the documented item
            // policy, or a pure disposal restriction may be stepped through.
            let a=if only{Some(actions[0])}
                   else if let Some(a)=pickup(game,s){Some(a)}
                   else if actions[..n].iter().all(|&a|a==0||discard(a))&&actions[..n].contains(&0){Some(0)}
                   else{None};
            if let Some(a)=a{
                let m=play(game,s,a);
                self.z.fuel+=460;self.z.hard+=1;
                follow=Some(short_front(m,a))
            }
        }
        let which=if let Some(f)=follow{
            self.states[id].next=self.through.len();
            self.through.push(f);
            if only{1}else{2}
        }else{3};
        self.states[id].route=which;
        Some(which)
    }
    fn law2(&mut self,id:usize,f:Front)->Option<Vec<Outcome>>{
        let g=self.data.p.game;
        let y=Outcome{id,p:1.,t:Trace2::default()};
        let mut pending=vec![(y,f,0u8)];
        let mut out=vec![];let tag=self.z.attempt as u64;
        for layer in 0..48{
            let mut wave=vec![];let epoch=tag*64+layer;
            let time=Instant::now();let mut inner=0u128;
            for (o,h,mode)in pending.drain(..){
                let s=self.states[o.id].s;
                let now=Instant::now();
                // A uses the inherited transition call exactly. B uses
                // the public generated print table for a suspended draw.
                let (den,raw)=if let Some(v)=resolve_market(g,h.m){v}
                else if self.cfg.por==0{branches(g,h.m,false)}
                else{
                    let view=generation_view(g,&h.m.state).ok()?;
                    branches(view.as_ref().unwrap_or(g),h.m,false)
                };
                inner+=now.elapsed().as_nanos();
                assert!(den>0 && raw.iter().map(|q|q.1).sum::<u64>()==den);
                self.z.raw+=raw.len();self.z.fuel+=350+raw.len()as u64*930;
                if self.z.raw>ROWS2 || self.states.len()+raw.len()>NST+40_000 {
                    self.z.miss=2;self.z.law+=inner;
                    self.z.prep+=time.elapsed().as_nanos()-inner;return None
                }
                let before=wave.len();let n=raw.len();
                for (u,w)in raw{
                    if w==0{continue}
                    let t=o.t.go(g,&s,h,&u,mode);
                    let j=self.intern(u);
                    fuse(&mut wave,&mut self.states[j].wave,epoch,Outcome{id:j,p:o.p*(w as f64/den as f64),t});
                }
                self.z.joins+=n+before-wave.len()
            }
            self.z.law+=inner;
            self.z.prep+=time.elapsed().as_nanos()-inner;
            self.can()?;
            let measure=Instant::now();let prior=self.z.gen+self.data.stats.net_ns;
            for row in wave{
                match self.route(row.id)? {
                    c @ (1|2)=>{
                        if c==1{self.z.forced+=1}else{self.z.fixed+=1}
                        pending.push((row,self.through[self.states[row.id].next],c));
                    }
                    _=>fuse(&mut out,&mut self.states[row.id].dest,tag,row)
                }
            }
            self.z.prep+=measure.elapsed().as_nanos().saturating_sub(self.z.gen+self.data.stats.net_ns-prior);
            if pending.is_empty(){
                let p=out.iter().map(|r|r.p).sum::<f64>();
                assert!((p-1.).abs()<1e-9);
                return Some(out)
            }
        }
        self.z.miss=6;None
    }
}
