// Propagate price changes on the installed tree, without mutating any of its
// sampling, proposal, paid-cost or estimate fields. No extra mass assigned.
#[derive(Default)]
struct Info6{leaves:usize,exact:usize,edges:usize,changed:usize,deep:usize,net:i64}
fn inject6(q:&Search2,z:&[Act6],dp:&mut proof5::Stage,lim:Limits6)->(Vec<f64>,Info6){
    let mut rank=vec![];
    let g=q.data.p.game;
    let r=&q.nodes[0];
    let mut info=Info6::default();
    let mut wanted=vec![false;r.acts.len()];
    for a in z{wanted[a.id]=true}
    for (i,n)in q.nodes.iter().enumerate(){
        if i!=0&&!wanted[n.root]{continue}
        for (j,a)in n.acts.iter().enumerate(){
            if !a.open() || (i==0&&!wanted[j]) || (i>0&&a.v>n.price()+1500.){continue}
            for u in &a.kids{
                let s=q.states[u.law.id].s;
                if s.won(){continue}
                let v=q.value(u).max(0.);
                let price=(u.law.p*n.p*(250.+v.min(18000.))/(1.+(a.v-n.price()).max(0.)/1500.)*1e6)as u64;
                rank.push((std::cmp::Reverse(price),u.law.id));
            }
        }
    }
    rank.sort_unstable();
    let mut idx=HashMap::<usize,Atom6>::default();
    for h in 0..=lim.depth.min(1){
        for &(_,k)in &rank{
            if used6(dp)>=lim.cap{break}
            let s=q.states[k].s;
            let row=idx.entry(k).or_insert(Atom6::new(s,1));
            if row.round>h||row.lo==row.hi{continue}
            let b=12+2*h;
            let v=dp.solve(g,(s,b,h));
            row.absorb(v,b,h);row.round=h+1;
        }
    }
    info.leaves=idx.len();info.exact=idx.values().filter(|q|q.lo==q.hi).count();
    let mut quotes:Vec<f64>=r.acts.iter().map(|a|a.v).collect();
    let mut value=vec![0.;q.nodes.len()];
    for (i,n)in q.nodes.iter().enumerate().rev(){
        if i>0&&!wanted[n.root]{value[i]=n.price();continue}
        let mut best=f64::INFINITY;
        for (j,a)in n.acts.iter().enumerate(){
            let mut v=a.v;
            if a.open() && (i>0||wanted[j]){
                let mut mass=0.;
                for k in &a.kids{
                    let old=q.value(k);
                    let mut x=if k.link==NIL{old}else{assert!(k.link>i);value[k.link]};
                    if let Some(t)=idx.get(&k.law.id){
                        let y=x.max(milli6(t.lo)).min(milli6(t.hi));
                        if (y-x).abs()>1e-7{info.changed+=1;if i>0{info.deep+=1}}
                        x=y;info.edges+=1
                    }
                    v+=k.law.p*(x-old);mass+=k.law.p
                }
                assert!((mass-1.).abs()<1e-8)
            }
            if i==0{quotes[j]=v}
            best=best.min(v)
        }
        assert!(best.is_finite());value[i]=best
    }
    info.net=scaled_t(value[0]-r.price());
    (quotes,info)
}
struct Plan6{
    dp:proof5::Stage, first:Vec<Atom6>, b:u8,t:u8,
}
impl Plan6{
    fn go(&mut self,g:&Game,s:State,hp:u32)->Option<(Move,u8,u64,usize)>{
        if !self.first.is_empty(){
            let a=self.first.iter().find(|a|a.s==s)?;
            self.b=a.b;self.t=a.t;
            self.first.clear();
        }
        let q=self.dp.memo.get(&(s,self.b,self.t))?;
        if q.hi==TOP6||q.worst>=hp{return None}
        let (m,c)=advance(g,s,&[q.a],true);
        self.b-=1;
        if !m.state.won(){self.t-=u8::from(m.turn)}
        Some((m,q.a,c,q.width))
    }
}
struct Run6{
    core:Run5,lim:Limits6,policy:Option<Plan6>,requests:usize,spent:u64,retired:bool,
}
struct Pick6{path:u128,len:u8,m:Move,c:u64,src:u8,which:usize,old:usize,n:usize,work:u64,ns:u128}
impl Run6{
    fn read(g:&Game,initial:State,x:&mut Tokens)->Self{
        let lim=Limits6::read(x);
        let core=Run5{base:g.clone(),initial,gate:0,mode:0,levels:0,attempts:0,tries:0,turn:1,
                      live:None,b:0,t:0,consumed:0};
        Self{core,lim,policy:None,requests:0,spent:0,retired:false}
    }
    fn choose(&mut self,s:State,hp:u32,net:&Net,cfg:Config2,step:usize,log:u8)->Pick6{
        let start=Instant::now();let g=&self.core.base;
        if let Some(p)=&mut self.policy{
            if let Some((m,a,c,w))=p.go(g,s,hp){
                self.core.turn+=m.turn as usize;
                println!("K {step} {} {} {w}",p.b,p.t);
                return Pick6{path:a as u128,len:1,m,c,src:2,which:0,old:0,n:0,work:0,ns:start.elapsed().as_nanos()}
            }
            self.retired=true;self.policy=None;
            println!("F {step} 1")
        }
        let mut q=Search2::new(g,s,net,cfg);q.branch2();
        let r=&q.nodes[0];let old=r.win;let mut lim=self.lim;
        let mut which=old;let mut src=0;let mut work=0;
        let base=q.commit();
        let life=proof5::situation(&s).1;
        let public=match lim.gate{
            0=>true,
            1=>self.core.turn>=2,
            2=>life<=54,
            3=>self.core.turn>=2&&life<=54,
            _=>{
                // Triage only, never evidence. No future outcomes or wall-clock features.
                let close=r.acts.iter().enumerate().any(|(j,a)|j!=old&&a.v<r.price()+600.
                    &&a.f.spent as f64*1000.<=r.price()+1e-5&&a.f.m!=base.m);
                let near=life<=54 || (base.m.turn&&proof5::situation(&base.m.state).1<=35);
                if !near||!close{lim.cap=(lim.cap/6).max(1).min(lim.cap)}
                if lim.gate==5{close&&near}else{close||near}
            }
        };
        if log>=2{root4(&q,step,&[])}
        if lim.mode!=0&&lim.cap>0&&lim.top>=2&&self.requests<lim.tries&&!self.retired
            &&public&&r.free()&&!s.won()&&s.x[121]==0&&!forced_only(&s)&&s.x[CHOICE]!=REDRAW
            &&(!base.m.state.won()||base.spent>0)&&r.price()>0.00001{
            let t=Instant::now();
            self.requests+=1;
            let mut acts=pickset6(&q,lim);
            let mut dp=proof5::Stage::new(s,(12,0,lim.cap,lim.atoms));
            let share=match lim.mode{4=>0,5=>lim.cap/2,_=>lim.cap};
            let proof=if share>0{sweep6(g,&mut acts,&mut dp,lim,hp,step,log,t,share)}else{None};
            let mut info=Info6::default();
            let mut updated:Vec<_>=r.acts.iter().map(|a|a.v).collect();
            let useproof=proof.is_some()&&matches!(lim.mode,2|5|6);
            if !useproof && matches!(lim.mode,4|5){
                (updated,info)=inject6(&q,&acts,&mut dp,lim);
            }
            if matches!(lim.mode,1|3|5){
                for a in &acts{updated[a.id]=a.project(updated[a.id],lim.mode!=1)}
            }
            if useproof{
                which=acts[proof.unwrap()].id;src=1;
            }else if !matches!(lim.mode,2|6){
                // Include untouched options at their original price.
                for j in 0..updated.len(){
                    if updated[j]<updated[which]-1e-7{which=j}
                }
                if updated[old]-updated[which]<=lim.threshold as f64/1e6{which=old}
                if which!=old{src=3}
            }
            let id=proof.unwrap_or(0);
            let chosen=&acts[id];
            let upper=chosen.hi;
            let lower=acts[0].lo;
            let victim=acts[0].hi;
            let mut menu=false;
            if proof.is_some(){
                menu=r.acts.iter().enumerate().all(|(j,a)|j==chosen.id||
                    acts.iter().find(|w|w.id==j).map_or(charge6(a.f),|w|w.lo)>=upper);
            }
            if log>0{
                for a in &acts{
                    println!("A6 {step} {} {} {} {} {} {} {} {} {} {} {} {} {}",a.id,a.f.path,a.f.len,a.f.spent,scaled_t(a.old),scaled_t(updated[a.id]),
                        a.lo,a.hi,a.den,a.law.len(),a.missing,a.visits,a.worst);
                    if a.id!=old{
                        if let Some((u,d,total,finite))=diff6(a,&acts[0]){
                            println!("D {step} {} {u} {d} {total} {}",a.id,finite as u8)
                        }
                    }
                    if log>=3{
                        for u in &a.law{
                            println!("G {step} {} {} {} {} {} {} {} {} {}",a.id,u.w,u.lo,u.hi,u.b,u.t,u.worst,u.round,write_state(u.s))
                        }
                    }
                }
                if log>=3 && proof.is_some(){
                    for u in &chosen.law{
                        if u.s.won(){continue}
                        dp.root=(u.s,u.b,u.t);
                        dp.expose(g,false)
                    }
                }
                if log==4{dp.expose(g,true)}
            }
            work=dp.m.nodes;self.spent+=work;
            let m=&dp.m;
            println!("J {step} {} {old} {which} {src} {lower} {victim} {} {upper} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {}",
               self.requests,chosen.id,chosen.worst,menu as u8,acts.len(),m.nodes,m.edges,m.rows,m.hits,
               m.turn,m.step,m.cap,m.omit,m.binding,info.leaves,info.exact,info.edges,info.changed,info.deep,info.net,
               scaled_t(r.price()),scaled_t(updated[old]),scaled_t(updated[which]),t.elapsed().as_nanos());
            if useproof{
                assert!(upper<lower && chosen.worst<hp && which!=old);
                self.policy=Some(Plan6{dp,first:std::mem::take(&mut acts[id].law),b:0,t:0})
            }
        }
        let f=if which==old{base}else{pre6(g,s,r.acts[which].f)};
        if src!=0{
            let (m,c)=advance(g,s,&f.path.to_le_bytes()[..f.len as usize],true);
            assert!(m==f.m&&c==u64::from(f.spent))
        }
        self.core.turn+=f.m.turn as usize;
        Pick6{path:f.path,len:f.len,m:f.m,c:f.spent.into(),src,which,old,n:r.acts.len(),work,ns:start.elapsed().as_nanos()}
    }
}
fn print6(step:usize,turn:usize,s:State,z:&Pick6,finalcode:u64){
    println!("T {step} {} {} {} {} {} {} {} {turn} {} {} {} {} {} {} {} {finalcode} {}",
        z.path,z.len,z.c,z.src,z.old,z.which,z.n,z.m.turn as u8,z.m.draw,z.m.state.x[FORK],z.work,z.ns,code10(s),code10(z.m.state),z.m.state.won()as u8)
}
fn execute6(g:&Game,initial:State,net:&Net,x:&mut Tokens){
    let cfg=Config2::read(x);let mut run=Run6::read(g,initial,x);
    let mut ar=stream(0,num(x),0);
    let log:u8=num(x);let single:u8=num(x);
    let mut s=if single!=0{read_state(x)}else{initial};
    if single!=0{run.core.turn=num(x)}
    let mut w=Work::default();
    let(mut paid,mut drinks)=(0u64,0usize);
    for j in 0..128{
        if s.won()||telegraph(g,&s).0>170{break}
        let turn=run.core.turn;
        let z=run.choose(s,u32::MAX,net,cfg,j,log);
        if single!=0{print6(j,turn,s,&z,0);break}
        paid+=z.c;drinks+=doses4(z.path,z.len);
        let v=draw(g,z.m,&mut w,&mut ar);
        print6(j,turn,s,&z,code10(v));s=v
    }
    println!("B {paid} {} {} {drinks}",s.won()as u8,code10(s))
}
fn native6(g:&Game,initial:State,net:&Net,x:&mut Tokens,opt:&mut Option<Run6>){
    let cfg=Config2::read(x);let j:usize=num(x);
    if j==0{*opt=Some(Run6::read(g,initial,x))}
    let run=opt.as_mut().unwrap();
    assert!(run.core.agrees(g,initial));
    let hp:u32=num(x);let s=read_state(x);let turn=run.core.turn;
    let z=run.choose(s,hp,net,cfg,j,0);
    print6(j,turn,s,&z,0)
}
