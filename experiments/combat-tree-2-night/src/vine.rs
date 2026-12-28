// An edge owns a complete law, or remains at its previous endpoint price.
// Prices use milli-HP internally. Distinct decision instances may share a
// public menu, never a reach, an ancestor or a search depth.
#[derive(Clone,Copy)]
struct Config2{
    mode:u8,por:usize,leaf:usize,depth:usize,groups:usize,fuel:u64,extra:u64,safety:usize,flags:u32
}
impl Config2{
    fn rotate(&self)->bool{matches!(self.mode,9|13|14|16)}
    fn more(&self)->(usize,bool){
        match self.mode{
            7|13|17|21=>(4,false),8|14|18|22=>(4,true),10|16|19|23=>(8,false),11|20|24=>(8,true),12=>(12,false),15=>(12,true),
            _=>(0,false)
        }
    }
    fn read(x:&mut Tokens)->Self{
        let mode=num(x);let w:usize=num(x);
        let t=Self{mode,por:w%100,leaf:w/100,depth:num(x),groups:num(x),fuel:num::<u64>(x)*1000,
                   extra:num::<u64>(x)*1000,safety:num(x),flags:num(x)};
        assert!(t.leaf<=4 && t.por<=15 && t.depth<=8 && t.safety>=2);
        t
    }
}
#[derive(Clone,Copy)]
struct Credit{
    law:Outcome, // true p and conditional path statistics
    source:usize, // initial quote state, which may be a representative
    link:usize,  // optional materialized decision on the ACTUAL state
    init:f64,    // immutable group-fill or exact shallow price
}
struct Move2 {
    f:Front,b:f64,v:f64,lo:f64,hi:f64,stamp:usize,kids:Vec<Credit>
}
impl Move2{
    fn new(q:Rate)->Self{
        let lo=q.f.spent as f64*1000.;
        let hi=if q.f.m.state.won(){lo}else{f64::INFINITY};
        Self{f:q.f,b:q.b,v:q.b,lo,hi,stamp:0,kids:vec![]}
    }
    fn open(&self)->bool{self.stamp!=0}
    fn need(&self)->bool{!self.open()&&!self.f.m.state.won()}
}
struct Node2{
    id:usize,parent:(usize,usize),root:usize,d:usize,p:f64,acts:Vec<Move2>,win:usize,lo:f64,hi:f64
}
impl Node2{
    fn select(&mut self,fixed:bool){
        self.win=0;
        self.lo=self.acts[0].lo;self.hi=self.acts[0].hi;
        if !fixed || self.d==0{
            for (j,a)in self.acts.iter().enumerate(){
                self.lo=self.lo.min(a.lo);self.hi=self.hi.min(a.hi);
                if a.v<self.acts[self.win].v-1e-8{self.win=j}
            }
        }
    }
    fn price(&self)->f64{self.acts[self.win].v}
    fn free(&self)->bool{self.acts.len()>1}
    fn order(&self)->(usize,usize,f64){
        let i=self.win;
        let k=self.acts.iter().enumerate().filter(|(j,_)|*j!=i)
            .min_by(|a,b|a.1.v.total_cmp(&b.1.v)).map_or(i,|q|q.0);
        (i,k,(self.acts[k].v-self.price()).max(0.))
    }
}
struct Search2<'a>{
    data:Data10<'a>,cfg:Config2,z:Watch2,por:PorStats,
    states:Vec<Public2>,key:Slab2,through:Vec<Front>,
    menus:Vec<Vec<Rate>>,nodes:Vec<Node2>,stop:u64,first:Instant
}
impl<'a> Search2<'a>{
    fn blank(g:&'a Game,s:State,net:&'a Net,cfg:Config2)->Self{
        Self{
            first:Instant::now(),data:setup(g,s,net,false),cfg,z:Watch2::default(),por:PorStats::default(),
            states:Vec::new(),key:Slab2::default(),through:Vec::new(),menus:Vec::new(),nodes:Vec::new(),stop:cfg.fuel
        }
    }
    fn new(g:&'a Game,s:State,net:&'a Net,cfg:Config2)->Self{
        let mut v=Self::blank(g,s,net,cfg);
        let h=v.intern(s);
        let k=v.price_list(h,true).expect("root menu");
        v.push(h,k,0,1.,(NIL,0),0);
        v.z.first=v.first.elapsed().as_nanos();
        v
    }
    fn push(&mut self,id:usize,k:usize,d:usize,p:f64,parent:(usize,usize),root:usize)->usize{
        let i=self.nodes.len();
        let mut node=Node2{id,parent,root,d,p,acts:self.menus[k].iter().copied().map(Move2::new).collect(),win:0,lo:0.,hi:0.};
        node.select(self.cfg.mode==3);
        self.nodes.push(node);
        i
    }
    fn value(&self,q:&Credit)->f64{if q.link==NIL{q.init}else{self.nodes[q.link].price()}}
    fn update(&mut self,mut i:usize,mut j:usize){
        let start=Instant::now();
        loop{
            let node=&self.nodes[i];let a=&node.acts[j];
            let mut sum=a.b;
            // The lower endpoint covers the installed menu only. A finite
            // upper endpoint requires a complete witness under every atom.
            let mut lo=a.f.spent as f64*1000.;
            let mut hi=if a.f.m.state.won(){lo}else{f64::INFINITY};
            if a.open(){
                sum=lo;hi=lo;
                for q in &a.kids{
                    let (l,h)=if q.link!=NIL{
                        let c=&self.nodes[q.link];(c.lo,c.hi)
                    }else if q.source==q.law.id{(0.,0.)}else{(0.,f64::INFINITY)};
                    sum+=q.law.p*(q.law.t.via+self.value(q));
                    lo+=q.law.p*(q.law.t.via+l);
                    hi+=q.law.p*(q.law.t.via+h);
                }
            }
            if self.cfg.mode>=6{self.z.fuel+=80+8*a.kids.len()as u64;}
            let node=&mut self.nodes[i];
            let a=&mut node.acts[j];a.v=sum;a.lo=lo;a.hi=hi;
            assert!(lo<=hi+1e-7 && sum>=lo-1e-7 && sum<=hi+1e-7);
            let old=node.win;node.select(self.cfg.mode==3);
            if i==0{
                self.z.swaps+=usize::from(old!=node.win);
                break
            }
            (i,j)=node.parent;
        }
        self.z.back+=start.elapsed().as_nanos();
    }
    // A heuristic hand grouping for pending quotes only. Never a rule
    // equivalence and never used to transfer a decision between states.
    fn bucket(&self,id:usize)->[u32;6]{
        let s=&self.states[id].s;
        let g=self.data.p.game;
        let mut at=0u32;let mut guard=0u32;let mut open=0u32;
        let mut active=s.h;
        while active!=0{
            let j=active.trailing_zeros() as usize/8;
            let n=u32::from(count(active,j));active&=!(255*one(j));
            let c=g.cards[j];
            let entry=u32::from(c.energy.max(1));
            at+=u32::from(c.hit)*n*2/(1+entry);
            guard+=u32::from(c.block)*n*2/(1+entry);
            if matches!(c.kind,2|5|6|7|8|9|10|11|13|14|18|19|23|24|38|43|67|78|83|88|89){open+=n;}
        }
        let k=match self.cfg.groups{4|5|7|8|9|10=>1,6=>2,q=>q};
        let unit=if k==1{9}else if k==2{6}else{4};
        let x=&s.x;
        let live=u32::from_le_bytes([x[0],x[1],x[2],x[57]]);
        let tag=u32::from_le_bytes([x[12],x[18],x[EXTRA_HP],x[120]]);
        let cost=u32::from_le_bytes([x[26],x[23],x[158],x[24]]);
        if x[24]!=0||x[136]!=0||x[378]!=0||x[383]!=0{
            return [live,tag,cost,u32::MAX,id as u32,0]
        }
        if self.cfg.groups>=8 {
            let (a,b,c)=basket(g,s);
            return [live,tag,cost,a,b,c*4+open.min(2)];
        }
        [live,tag,cost,at/unit,guard/unit,open.min(k as u32)]
    }
    fn representatives(&mut self,law:&[Outcome])->Vec<usize>{
        let at=Instant::now();
        let mut rep:Vec<usize>=law.iter().map(|q|q.id).collect();
        let limit=match self.cfg.groups{0=>usize::MAX,4|8=>66,5|10=>145,6|9=>26,7=>300,_=>12};
        if law.len()>limit{
            let mut map=HashMap::<[u32;6],usize>::default();
            let mut entries=vec![];let mut slots=Vec::with_capacity(law.len());
            for q in law{
                if self.states[q.id].route==4{slots.push(NIL);continue}
                let h=self.bucket(q.id);
                let k=*map.entry(h).or_insert_with(||{entries.push((q.id,q.p));entries.len()-1});
                if q.p>entries[k].1{entries[k]=(q.id,q.p)}
                slots.push(k)
            }
            for (i,&k)in slots.iter().enumerate(){if k!=NIL{rep[i]=entries[k].0}}
            self.z.fuel+=law.len()as u64*if self.cfg.groups>=8{340}else{180}
        }
        self.z.group_ns+=at.elapsed().as_nanos();
        rep
    }
    fn prepare_law(&mut self,i:usize,j:usize)->Option<Vec<Credit>>{
        self.can()?;
        let z=&self.nodes[i];
        let (id,f,d,r,p)=(z.id,z.acts[j].f,z.d,if i==0{j}else{z.root},z.p);
        let law=self.law2(id,f)?;
        let rep=self.representatives(&law);
        let mut batch=Vec::with_capacity(law.len());
        for (a,src)in law.into_iter().zip(rep){
            let mut q=Credit{law:a,source:src,link:NIL,init:0.};
            if self.states[a.id].route!=4{
                let k=self.price_list(src,false)?;
                if a.id==src{
                    q.link=self.push(src,k,d+1,p*a.p,(i,j),r);
                    q.init=self.nodes[q.link].price();
                }else{
                    let v=&self.menus[k];
                    q.init=if self.cfg.mode==3{v[0].b}else{v.iter().map(|x|x.b).fold(f64::INFINITY,f64::min)};
                    self.z.estimates+=1;
                }
            }
            batch.push(q)
        }
        self.can()?;
        Some(batch)
    }
    fn expand(&mut self,i:usize,j:usize)->Option<()>{
        let prev=self.nodes.len();
        self.z.attempt+=1;
        let Some(v)=self.prepare_law(i,j) else{
            self.nodes.truncate(prev);self.z.abort+=1;return None
        };
        self.z.commits+=1;self.z.atom+=v.len();
        let d=self.nodes[i].d;
        let slot=&mut self.nodes[i].acts[j];
        assert!(slot.need());
        slot.stamp=self.z.commits;slot.kids=v;
        self.z.opened[d]+=1;
        self.z.distant=self.z.distant.max(d+1);
        self.update(i,j);
        self.record(1,i,j,NIL);
        Some(())
    }
    fn refine(&mut self,i:usize,j:usize,k:usize)->Option<()>{
        let z=&self.nodes[i];
        let q=z.acts[j].kids[k];
        let (d,p,root)=(z.d+1,z.p*q.law.p,if i==0{j}else{z.root});
        assert!(q.link==NIL && q.source!=q.law.id);
        let v=self.price_list(q.law.id,false)?;
        self.can()?;
        let w=self.push(q.law.id,v,d,p,(i,j),root);
        self.nodes[i].acts[j].kids[k].link=w;
        self.z.reopen+=1;
        self.update(i,j);
        self.record(2,i,j,k);
        Some(())
    }
    fn undo(&mut self,prev:usize,done:Vec<(usize,usize)>){
        for (i,j) in done.into_iter().rev(){
            let a=&mut self.nodes[i].acts[j];
            a.kids.clear();a.stamp=0;
            self.update(i,j);self.record(3,i,j,NIL);
        }
        self.nodes.truncate(prev)
    }
    fn exact_levels(&mut self,n:usize)->bool{
        let mut first=0;
        for d in 0..n{
            let prev=self.nodes.len();
            let mut done=vec![];
            for i in first..prev{
                assert_eq!(self.nodes[i].d,d);
                for j in 0..self.nodes[i].acts.len(){
                    if !self.nodes[i].acts[j].need(){continue}
                    if self.expand(i,j).is_none(){
                        self.undo(prev,done);
                        return false
                    }
                    done.push((i,j));
                }
            }
            first=prev;
            self.z.done=d+1;
            if d==0{self.z.core=self.z.menus;}
            self.record(0,0,d+1,NIL);
        }
        true
    }
}

type Job2=(i64,Reverse<(usize,usize,usize)>);
struct Lane2{heap:BinaryHeap<Job2>,rotation:Vec<i64>}
impl Search2<'_>{
    fn score2(&self,i:usize,j:usize,k:usize)->f64{
        let v=&self.nodes[i];let a=&v.acts[j];
        let mut path=v.p;
        let price;
        let threat;
        let mut split=1.;
        if k==NIL{
            let m=&a.f.m;
            let st=m.state;
            price=a.v*0.001;
            threat=telegraph(self.data.p.game,&st).0 as f64;
            if m.state.x[FORK]!=0{split=4.}
            else if m.draw!=0{
                let n=pile_n(st.b);
                let t=if n<m.draw{pile_n(st.r)}else{n};
                let r=if n<m.draw{m.draw-n}else{m.draw};
                split=1.+0.26*f64::from(r.min(t.saturating_sub(r)))*f64::from(t.saturating_sub(2));
            }
        }else{
            let l=&a.kids[k];path*=l.law.p;
            let st=&self.states[l.law.id].s;
            price=l.init*0.001;
            threat=telegraph(self.data.p.game,st).0 as f64;
            split=0.68;
        }
        // A priced risk is a priority hint only. A lower-ranked action can
        // still win after a correction through multiple minimizations.
        let gap=(a.v-v.price()).max(0.)*0.001;
        let r=if i==0{j}else{v.root};
        let delta=((self.nodes[0].acts[r].v-self.nodes[0].price())*0.001).max(0.);
        let danger=if threat>=14.{1.6}else{1.};
        let close=if k==NIL && split==1.{1.7}else{1.};
        path*danger*close*(1.0+price.min(26.)*0.20+threat.min(30.)*0.09)
           /((1.+0.85*gap)*(1.+delta*0.57)*split.sqrt())
    }
    fn jobs(&mut self,l:&mut Lane2,start:usize,end:usize){
        let now=Instant::now();
        for i in start..end{
            let v=&self.nodes[i];
            for (j,a)in v.acts.iter().enumerate(){
                let mut add=|k:usize|{
                    let r=if i==0{j}else{v.root};
                    let score=if self.cfg.mode==2{
                        l.rotation[r]+=1;-l.rotation[r]
                    }else{(self.score2(i,j,k)*1e12).round()as i64};
                    l.heap.push((score,Reverse((i,j,k))));
                };
                if a.open(){
                    for (k,c)in a.kids.iter().enumerate(){
                        if c.link==NIL && c.law.id!=c.source {add(k)}
                    }
                }else if v.d<self.cfg.depth && v.free() && a.need(){add(NIL)}
            }
        }
        self.z.order+=now.elapsed().as_nanos();
    }
    fn branch2(&mut self){
        self.record(0,0,0,NIL);
        if self.cfg.depth==0 || !self.nodes[0].free(){return}
        if matches!(self.cfg.mode,0|3){
            self.exact_levels(self.cfg.depth);return
        }
        if self.cfg.mode==4{
            if !self.exact_levels(1){return}
        }else{
            // Each installed proposal covers its own complete support.
            let mut order=(0..self.nodes[0].acts.len()).collect::<Vec<_>>();
            order.sort_by(|&a,&b|self.nodes[0].acts[a].v.total_cmp(&self.nodes[0].acts[b].v));
            for j in order{
                if self.nodes[0].acts[j].need() && self.expand(0,j).is_none(){return}
            }
            self.z.done=1;self.z.core=self.z.menus;
            self.record(0,0,1,NIL);
        }
        if self.cfg.extra!=0{self.stop=self.z.fuel+self.cfg.extra}
        if self.cfg.more().0>0 && self.enrich(0).is_none(){return}
        if self.cfg.depth==1 && self.cfg.groups==0{return}
        if self.cfg.mode>=6{self.allocate();return}
        let mut queue=Lane2{heap:BinaryHeap::new(),rotation:vec![0;self.nodes[0].acts.len()]};
        self.jobs(&mut queue,0,self.nodes.len());
        while let Some((_,Reverse((i,j,k))))=queue.heap.pop(){
            if self.can().is_none(){break}
            let start=self.nodes.len();
            if k==NIL{
                if self.expand(i,j).is_none(){break}
                if self.cfg.groups>0{
                    // Reopen only residuals introduced by the new action.
                    let at=Instant::now();
                    for (r,c)in self.nodes[i].acts[j].kids.iter().enumerate(){
                        if c.link!=NIL || c.law.id==c.source{continue}
                        let root=self.nodes[i].root;
                        let score=if self.cfg.mode==2{
                            queue.rotation[root]+=1;-queue.rotation[root]
                        }else{(self.score2(i,j,r)*1e12).round()as i64};
                        queue.heap.push((score,Reverse((i,j,r))));
                    }
                    self.z.order+=at.elapsed().as_nanos();
                }
            }else if self.refine(i,j,k).is_none(){self.z.abort+=1;break}
            self.jobs(&mut queue,start,self.nodes.len());
        }
    }
}
