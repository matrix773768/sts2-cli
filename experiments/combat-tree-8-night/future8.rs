//! Paired scenario search. A ticket is generated without consulting the played world.
//! The target schedule is a function of pre-reveal proposals. Each continuation sees only its own board.
use super::*;
use plans8::{Menu,END,RANDOM,WIN,DEAD,CHOICE};
use hands8::Bank;
use tactics8::*;
#[derive(Copy,Clone)]
pub struct Cfg{
    pub width:usize,pub samples:usize,pub horizon:u32,pub reopen:usize,pub tag:u64,pub beam:usize,pub effort:usize,
    pub event:usize,pub extend:u32,pub short:usize,pub shared:usize,pub paired:bool,pub audit:bool,pub combo:bool,
    pub fast:bool,pub pot:f64,pub weight:f64,pub mix:f64,pub inner:usize,pub blend:f64,pub penalty:f64,
    pub portion:f64,pub tactic:usize,pub hinge:bool,
    pub focused:bool,pub propose:usize,pub anchor:f64,pub spectrum:Option<(usize,usize)>,pub belt:usize,
    pub bridge:u32,pub threat:usize,pub sand:usize
}
impl Cfg{
    pub fn parse(x:&V)->Self{
        let u=|k:&str,d:u64|x[k].as_u64().unwrap_or(d)as usize;
        let c=Self{width:u("width",7),samples:u("samples",5),horizon:u("turns",2)as u32,reopen:u("reopen",1),
            tag:x["tag"].as_u64().unwrap_or(19709),beam:u("beam",5),effort:u("effort",85),event:u("event",0),extend:u("extend",5)as u32,
            short:u("short",3),shared:u("share",3),paired:x["paired"]!=false,audit:x["audit"]==true,combo:x["combo"]!=false,fast:x["fast"]==true,
            pot:x["pot"].as_f64().unwrap_or(1.),weight:x["weight"].as_f64().unwrap_or(1.),mix:x["mix"].as_f64().unwrap_or(1.),
            inner:u("inner",12),blend:x["blend"].as_f64().unwrap_or(0.),penalty:x["penalty"].as_f64().unwrap_or(64.),
            portion:x["portion"].as_f64().unwrap_or(0.5),tactic:u("tactic",0),hinge:x["hinge"]==true,
            focused:x["focused"]==true,propose:u("propose",0),anchor:x["anchor"].as_f64().unwrap_or(0.),
            bridge:u("bridge",0)as u32,threat:u("threat",0),sand:u("sand",0),
            spectrum:x["spectrum"].as_array().map(|v|(v[0].as_u64().unwrap()as usize,v[1].as_u64().unwrap()as usize)),belt:u("belt",0)};
        assert!(c.propose<=64&&(0.0..=0.85).contains(&c.anchor));
        assert!((2..=48).contains(&c.width)&&(1..=1024).contains(&c.samples)&&c.horizon>0&&c.beam>0&&c.extend>=c.horizon&&c.short>=2);
        c
    }
}
fn scramble(mut v:u64)->u64{
    v=(v^(v>>30)).wrapping_mul(0xbf58476d1ce4e5b9);
    v=(v^(v>>27)).wrapping_mul(0x94d049bb133111eb);
    v^(v>>31)
}
#[derive(Default)]
struct Stats{
    edges:usize,menus:usize,opens:usize,inner_edges:usize,inner_menus:usize,reuse:usize,replay:usize,branch:usize,
    chance:usize,cap:usize,setup:u64,play:u64,mu:u64,think:u64,cloned:u64,index:u64,gen:u64,new_actions:usize,queue:usize,bank:Bank,
    net:u64,eval:usize,leaf_edges:usize,missing:usize,uses:usize,belt_ns:u64,through:usize,extra:usize,over:usize,
    escaped:usize,sand_extra:usize
}
#[derive(Default,Copy,Clone)]
struct Mark{
    turns:u32,attack:bool,heavy:bool,kill:bool,phase:bool,shuffle:bool,reveal:bool,death:bool,won:bool,
    far:u32,same:usize,opens:usize,drink:usize,attacks:usize,first:u32
}
struct Walk{
    d:Driver,f:Frame,origin:i32,turn:u32,steps:usize,op:Option<usize>,fee:f64,
    reached:Mark,done:Option<i32>,todo:std::collections::VecDeque<usize>,
    ask:bool,last_event:usize,quote:Option<f64>,first_observation:u64
}
// Diagnostic only. Different signatures imply a different public observation. Equal
// signatures are NOT grounds to merge, cancel cost, share actions, or end a branch.
fn signature(f:&Frame,done:Option<i32>)->u64{
    use std::hash::{Hash,Hasher,DefaultHasher};
    let mut z=DefaultHasher::new();
    done.hash(&mut z);
    if let Some(b)=f.view().combat{
        (b.turn,b.energy,b.hp,b.block,&b.powers,&b.potions).hash(&mut z);
        for c in &b.hand{(&c.kind,c.level,c.cost).hash(&mut z)}
        if let Some(q)=&b.choice{(&q.kind,&q.options,&q.picked).hash(&mut z)}
        for e in &b.enemies{(&e.kind,e.hp,e.block,&e.intent,&e.attack,&e.powers).hash(&mut z)}
    }
    z.finish()
}
fn distinct(q:&[Walk],first:bool)->usize{
    let mut seen=Vec::new();
    for w in q{
        let k=if first{w.first_observation}else{signature(&w.f,w.done)};
        if !seen.contains(&k){seen.push(k)}
    }
    seen.len()
}
fn stock(b:&Board)->usize{b.top.len()+b.bottom.len()+b.bag.iter().map(|x|x.1).sum::<usize>()}
fn phase(b:&Board,next:&Board)->bool{
    // Public change of enemy roster, or HP rising sharply in an existing slot. A transition proxy.
    next.enemies.len()!=b.enemies.len()||next.enemies.iter().zip(&b.enemies).any(|(y,x)|x.kind!=y.kind||y.hp>x.hp+15)
}
impl Walk{
    fn new(menu:&Menu,route:usize,k:usize,c:Cfg,s:&mut Stats)->Res<Self>{
        let setup=Instant::now();let tip=&menu.plans[route];let parent=&menu.heads[tip.id];let root=&menu.heads[0];
        let start=root.f.view().combat.unwrap();
        let seed=scramble(c.tag^(k as u64+1).wrapping_mul(0x9e3779b97f4a7c15)^if c.paired{0}else{scramble(route as u64+1)});
        // Mode 0 replays each prefix from scratch. Mode 1 reuses its exact node, never another suffix.
        let re;
        let p=if c.shared&1==0&&!parent.path.is_empty(){
            let mut d=root.d.clone();let mut f=root.f.clone();
            for &i in &parent.path{
                f=step(&mut d,&f,i)?;s.replay+=1;
            }
            if c.audit{assert_eq!(f.view().combat,parent.f.view().combat);assert_eq!(f.view().menu,parent.f.view().menu)}
            re=plans8::Head{d,f,path:vec![],sunk:parent.sunk};&re
        }else{
            s.reuse+=parent.path.len();parent
        };
        let (world,cloned,generated)=p.d.environment().paired_world_profile(seed);
        let mut d=Driver::from_environment(world);
        let f=p.f.clone();
        if c.audit{
            let observed=d.observe();assert_eq!(observed.view().combat,f.view().combat);assert_eq!(observed.view().menu,f.view().menu);
        }
        s.cloned+=cloned;s.gen+=generated;s.setup+=setup.elapsed().as_nanos()as u64;
        s.branch+=1;
        if matches!(tip.kind,END|RANDOM){s.chance+=1}
        let b=f.view().combat.unwrap();
        let reached=Mark{kill:alive(b)<alive(start),drink:start.potions.len().saturating_sub(b.potions.len()),phase:phase(start,b),..Mark::default()};
        Ok(Self{d,f,origin:start.hp,turn:start.turn,steps:0,op:Some(tip.last),fee:p.sunk*c.pot,
            reached,done:None,todo:Default::default(),ask:false,last_event:0,quote:None,first_observation:0})
    }
    fn one(&mut self,j:usize,c:Cfg,s:&mut Stats)->Res<()>{
        let clock=Instant::now();
        let v=self.f.view();let b=v.combat.unwrap();let a=v.menu[j];
        self.fee+=cost(b,a)*c.pot;
        if matches!(a,Action::DrinkPotion{..}){self.reached.drink+=1}
        let g=if c.fast{self.d.vstep(&self.f,local(&self.f,j)?).map_err(|q|format!("forecast-{q:?}"))?}
            else{step(&mut self.d,&self.f,j)?};
        self.steps+=1;s.edges+=1;
        let over=g.view().combat.is_none()||self.d.environment().outcome().is_some();
        let h=&mut self.reached;
        self.last_event=0;
        let elapsed=g.view().combat.is_some_and(|y|y.turn>b.turn);
        let took_turn=elapsed||over&&matches!(a,Action::EndTurn);
        if took_turn{
            let debt=danger(b);let delta=b.turn.saturating_sub(self.turn)+1;
            h.turns=h.turns.max(delta);
            if debt>0{
                h.attack=true;h.attacks+=1;
                if h.first==0{h.first=delta}
                self.last_event|=1;
                if debt>=16{h.heavy=true;self.last_event|=2}
            }
        }
        if over{
            let dead=self.d.environment().outcome()==Some(Outcome::Death)||g.view().run.hp<=0;
            h.won=!dead;h.death=dead;h.kill|=!dead;
            self.done=Some(if dead{0}else{g.view().run.hp});
        }else{
            let y=g.view().combat.unwrap();
            h.turns=h.turns.max(y.turn.saturating_sub(self.turn));
            if alive(y)<alive(b){h.kill=true;self.last_event|=4}
            if phase(b,y){h.phase=true;self.last_event|=8}
            if !c.fast&&stock(y)>stock(b)&&y.discard.len()<b.discard.len()+b.hand.len(){h.shuffle=true;self.last_event|=16}
            let signal=!elapsed&&(y.choice.is_some()||y.hand.len()+matches!(a,Action::PlayCard{..})as usize>b.hand.len());
            if signal{h.reveal=true}
            if self.todo.is_empty()&&(elapsed||signal||self.steps==1){self.ask=true}
            if elapsed{self.todo.clear();self.ask=true}
        }
        if self.steps==1{self.first_observation=signature(&g,self.done)}
        self.f=g;
        s.play+=clock.elapsed().as_nanos()as u64;
        Ok(())
    }
    fn forward(&mut self,limit:u32,target:usize,route:usize,c:Cfg,s:&mut Stats)->Res<()>{
        if self.done.is_some(){return Ok(())}
        while self.steps<84{
            let depth=self.reached.turns;
            let beyond=depth>=limit||target!=0&&depth>c.horizon&&self.last_event&target!=0;
            if beyond{
                let b=self.f.view().combat.unwrap();
                if !pending(b){
                    if c.sand&8!=0&&depth<c.horizon+3&&(1..=2).contains(&sand8::left(b)){
                        s.sand_extra+=1;
                    }else{
                        if c.bridge==0||depth>=c.horizon+c.bridge||!threat8::near(b){break}
                        s.over+=1;
                    }
                }
                s.extra+=1;
            }
            let j=if let Some(i)=self.op.take(){i}
            else if let Some(i)=self.todo.pop_front(){s.queue+=1;i}
            else{
                s.menus+=1;
                let b=self.f.view().combat.unwrap();
                let allowed=self.f.view().menu.len()-self.f.view().masked.is_some()as usize;
                let tactical=self.ask&&self.reached.opens<c.reopen&&allowed>1&&
                    (depth>0||b.choice.is_some()||self.reached.reveal)&&
                    (c.tactic==0||critical(b,c.tactic));
                self.ask=false;
                let suggested=if c.belt==0{None}else{
                    let watch=Instant::now();
                    let hint=belt8::suggest(&self.f,c.belt);
                    s.belt_ns+=watch.elapsed().as_nanos()as u64;hint
                };
                let escape=if c.sand&2!=0{sand8::forecast(&self.f)}else{None};
                if let Some(j)=suggested{
                    s.uses+=1;self.ask=true;j
                }else if let Some(j)=escape{
                    s.escaped+=1;self.ask=true;j
                }else if tactical{
                    let start=Instant::now();
                    // A child tactical search has its own blindfold, independent of the scenario it is scoring.
                    let sanitized=Driver::from_environment(self.d.environment().paired_world(0xb335cf0));
                    let calc=plans8::build(&sanitized,&self.f,3,2,c.inner,6)?;
                    let selected=calc.plans[0].path(&calc);
                    if calc.plans.len()>=2{
                        s.opens+=1;self.reached.opens+=1;self.reached.far=self.reached.far.max(depth);
                        self.reached.same+=(depth==0)as usize;
                    }
                    self.todo.extend(selected.into_iter().skip(1));
                    s.inner_menus+=calc.expanded;s.inner_edges+=calc.tried;s.index+=calc.index;s.new_actions+=calc.plans.len();
                    s.think+=start.elapsed().as_nanos()as u64;
                    calc.plans[0].path(&calc)[0]
                }else{
                    let clock=Instant::now();
                    let i=if c.combo{s.bank.pick(&self.f,route,c.shared&2!=0)?}
                        else{order(&self.f,0,1).first().copied().ok_or("empty-mu")?};
                    s.mu+=clock.elapsed().as_nanos()as u64;i
                }
            };
            if beyond&&matches!(self.f.view().menu[j],Action::EndTurn){s.through+=1}
            self.one(j,c,s)?;
            if self.done.is_some(){return Ok(())}
        }
        if self.steps==84{s.cap+=1}
        if c.blend>0.{
            let before=Instant::now();
            let (q,e,n,gap)=leaf8::horizon(&self.d,c.penalty,c.pot)?;
            self.quote=if gap==0{Some(q)}else{None};s.eval+=n;s.leaf_edges+=e;s.missing+=gap;
            s.net+=before.elapsed().as_nanos()as u64;
        }
        Ok(())
    }
    fn price(&self,c:Cfg)->(f64,f64){
        if let Some(h)=self.done{
            (self.fee+(self.origin-h)as f64+if h==0{155.}else{0.},0.)
        }else{
            let b=self.f.view().combat.unwrap();
            let future=tail(b)*c.weight;
            let recovery=if relic(b,"BurningBlood"){6.0_f64.min((b.max_hp-b.hp)as f64+future)}else{0.};
            let local=threat8::unresolved(b,c.threat,future,recovery);
            let estimate=if let Some(y)=self.quote{local*(1.-c.blend)+c.blend*y}else{local};
            let estimate=if c.sand&4!=0{sand8::risk(b,estimate)}else{estimate};
            (self.fee+(self.origin-b.hp)as f64+estimate,estimate)
        }
    }
}

// The scores below are priorities, not estimates to be added to combat costs.
#[derive(Default)]
struct Window{ready:i32,debt:i32,life:i32,strength:i32,foes:i32,pressure:i32,shuffle:bool,active:bool}
fn features(w:&Walk)->Window{
    if w.done.is_some(){return Window::default()}
    let b=w.f.view().combat.unwrap();
    let e=b.enemies.iter().filter(|e|e.hp>0).min_by_key(|e|e.hp+e.block);
    let weakness=e.map_or(0,|e|e.hp+e.block);
    let mut hit_now=0;let mut cover=0;
    for c in &b.hand{
        if c.cost>b.energy{continue}
        if c.card_type=="Attack"{hit_now+=hit(c,b,e)}
        if c.block>0{cover+=(c.block+power(&b.powers,"Dexterity")).max(0)}
    }
    Window{ready:hit_now-weakness,debt:(incoming(b)-cover).max(0),life:b.hp,strength:power(&b.powers,"Strength"),
        foes:alive(b)as i32,pressure:incoming(b),shuffle:stock(b)<5,active:true}
}
fn critical(b:&Board,style:usize)->bool{
    let near=b.enemies.iter().any(|x|x.hp>0&&x.hp+x.block<=16);
    let attack=incoming(b);
    let emergency=attack>0&&b.hp<=attack+6;
    if style==1{emergency||near||attack>=13||b.choice.is_some()}
    else if style==2{emergency||attack>=15||b.choice.is_some()||alive(b)>1&&near}
    else{emergency||attack>=20}
}
fn opportunity(a:&Walk,b:&Walk)->[f64;7]{
    let x=features(a);let y=features(b);
    if !x.active&&!y.active{return [0.;7]}
    let mut w=[0.;7];
    if !x.active||!y.active{w[0]=7.;return w}
    let diff=|a:i32,b:i32|(a-b).abs()as f64;
    if (x.ready>=0)!=(y.ready>=0){w[1]=14.}else if x.ready.abs().min(y.ready.abs())<=8{w[1]=diff(x.ready,y.ready).min(8.)}
    w[2]=diff(x.debt,y.debt).min(15.)+diff(x.pressure,y.pressure).min(10.)*0.4;
    if (x.life-x.debt).min(y.life-y.debt)<12{w[3]=diff(x.life-x.debt,y.life-y.debt).min(10.)*1.3}
    w[4]=diff(x.foes,y.foes)*8.+diff(x.strength,y.strength).min(6.);
    w[5]=if x.shuffle!=y.shuffle{5.}else if x.shuffle{1.}else{0.};
    w[6]=if (x.pressure>=16)!=(y.pressure>=16){7.}else if x.pressure.max(y.pressure)>=16{3.}else{0.};
    w
}
fn avg(v:&[Walk],c:Cfg)->f64{v.iter().map(|x|x.price(c).0).sum::<f64>()/v.len()as f64}
fn detail(v:&[Walk],c:Cfg)->V{
    let mut tally=[0usize;15];let mut future=0.;let mut samples=Vec::new();
    for w in v{
        let h=w.reached;
        let a=[h.attack as usize,h.heavy as usize,h.kill as usize,h.phase as usize,h.shuffle as usize,h.reveal as usize,
            h.death as usize,h.won as usize,h.same,h.opens,h.far as usize,h.turns as usize,h.drink,h.attacks,(h.far>0)as usize];
        for (x,n)in a.iter().enumerate(){tally[x]+=n}
        let (p,r)=w.price(c);future+=r;
        if c.audit{samples.push(json!([p,r,a,h.first,w.steps]))}
    }
    let mut depth=[0usize;9];
    let mut opens=[0usize;6];
    let mut attack=[0usize;9];
    for w in v{
        let h=w.reached;
        depth[if h.opens==0{0}else{(1+h.far as usize).min(8)}]+=1;
        opens[h.opens.min(5)]+=1;
        attack[(h.first as usize).min(8)]+=1;
    }
    json!({"sum":tally,"tail":future,"traces":samples,"depth":depth,"times":opens,"first":attack})
}
fn priority(a:&[i32;7],b:&[i32;7])->usize{
    // The comparison is made before either observation arrives.
    if a[5]!=b[5]{4|1|8}
    else if a[4]!=b[4]||a[3]!=b[3]{2|4|8}
    else if a[6]==RANDOM as i32||b[6]==RANDOM as i32{16|1|4}
    else if a[1]!=b[1]||a[0]!=b[0]{1|4}
    else{2|4|16}
}
fn shortlist(menu:&mut Menu,c:Cfg,s:&mut Stats)->Res<Vec<Option<f64>>>{
    if c.propose==0&&c.anchor==0.{return Ok(vec![None;menu.plans.len()])}
    let clock=Instant::now();
    let hp=menu.heads[0].f.view().combat.unwrap().hp;
    let mut q=Vec::new();
    for tip in &menu.plans{
        let h=&menu.heads[tip.id];let b=h.f.view().combat.unwrap();
        let (v,e,n,gap)=leaf8::quote(&h.d,Some((&h.f,tip.last)),c.penalty,c.pot)?;
        s.eval+=n;s.leaf_edges+=e;s.missing+=gap;
        let prior=if gap==0{Some(v+(hp-b.hp)as f64+h.sunk*c.pot)}else{None};
        q.push(prior)
    }
    let mut ix=(0..q.len()).collect::<Vec<_>>();
    let blend=|i:usize|{
        let rough=menu.plans[i].estimate+hp as f64;
        q[i].map_or(rough,|fresh|0.87*fresh+0.13*rough)
    };
    ix.sort_by(|&i,&j|blend(i).total_cmp(&blend(j)));
    ix.truncate((c.width*3/4).max(2));
    for j in 0..q.len(){
        if ix.len()>=c.width{break}
        if !ix.contains(&j){ix.push(j)}
    }
    ix.sort_unstable();
    let mut key=0;
    menu.plans.retain(|_|{key+=1;ix.contains(&(key-1))});
    s.net+=clock.elapsed().as_nanos()as u64;
    Ok(ix.iter().map(|&j|q[j]).collect())
}
pub fn decide(d:&Driver,f:&Frame,c:Cfg)->Res<(Vec<(usize,Frame)>,V)>{
    let timer=Instant::now();
    let legal=f.view().menu.len()-f.view().masked.is_some()as usize;
    if legal==0{return Err("no-menu".into())}
    if legal==1{return Ok((vec![(f.native_index(0).unwrap(),f.clone())],json!({"forced":true})))}
    let sand=c.sand&1!=0&&sand8::left(f.view().combat.unwrap())>0;
    let mut menu=plans8::propose(d,f,c.width.max(c.propose),c.beam,c.effort,11,c.focused,sand)?;
    let mut s=Stats::default();let mut rows=Vec::new();let mut costs=Vec::new();
    let all=menu.plans.len();let mut prior=shortlist(&mut menu,c,&mut s)?;
    if let Some((i,j))=c.spectrum{
        assert!(i<j&&j<menu.plans.len()&&c.audit&&c.blend==0.&&c.anchor==0.&&c.event==3&&c.portion==1.&&c.extend==c.horizon+2&&!c.hinge);
        let mut pos=0;
        menu.plans.retain(|_|{pos+=1;pos==i+1||pos==j+1});
        prior=vec![prior[i],prior[j]];
    }
    let m=menu.plans.len();
    if m<2{return Err("no-rival".into())}
    for j in 0..m{
        let mut batch=Vec::with_capacity(c.samples);
        for k in 0..c.samples{
            let mut w=Walk::new(&menu,j,k,c,&mut s)?;
            w.forward(c.horizon,0,j,c,&mut s)?;
            batch.push(w);
        }
        costs.push(avg(&batch,c));rows.push(batch);
    }
    let diagnostic=Instant::now();
    let diversity=rows.iter().map(|batch|[distinct(batch,true),distinct(batch,false)]).collect::<Vec<_>>();
    let diagnostic_ns=diagnostic.elapsed().as_nanos()as u64;
    let mut priority_ns=0;
    let mut order=(0..m).collect::<Vec<usize>>();
    order.sort_by(|&x,&y|costs[x].total_cmp(&costs[y]));
    let original=order.clone();let mut changed=Vec::new();
    let mut prices=costs.clone();
    let mut marks=vec![];let mut allocation=vec![];let mut cutoffs=vec![];
    let mut spectrum=vec![];
    if c.event>=3{
        // Select numerical refinement locations only. Never pass the scores, the rival's board
        // or the selected ticket to an action proposal or rollout policy.
        let priority_clock=Instant::now();
        let q0=order[0];let q1=order[1];
        let active=&order[..c.short.min(m)];
        for k in 0..c.samples{
            let mut summary=[0.;7];let mut best=-1.;
            for &j in &active[1..]{
                let v=opportunity(&rows[q0][k],&rows[j][k]);
                let impact=v.iter().sum::<f64>()/(1.+(costs[j]-costs[q0]).abs()/7.);
                if impact>best{best=impact;summary=v}
            }
            marks.push((k,best,summary))
        }
        let mut indices=(0..c.samples).collect::<Vec<_>>();
        let tie=|i:usize|scramble((i as u64+1).wrapping_mul(0xa56df3cc8d1954a1)^c.tag^0xe05339e415375375);
        let quota=((c.samples as f64*c.portion).round()as usize).clamp(1,c.samples);
        if c.event==5||c.event==6||c.event==7{
            assert!(c.portion==0.5&&c.samples%2==0);
            if c.event==6{
                // Untargeted permutation. The fixed per-index keys do not consult either route.
                indices.sort_by_key(|&i|tie(i));
            }else{
                let adjusted=|i:usize|{
                    if c.event==5{return marks[i].1}
                    let q=marks[i].2;
                    (2.4*q[0]+q[1]+q[2]+2.*q[3]+q[4]+0.1*q[5]+0.5*q[6])*
                        marks[i].1/q.iter().sum::<f64>().max(1e-5)
                };
                indices.sort_by(|&i,&j|adjusted(j).total_cmp(&adjusted(i)));
                let top=((c.samples as f64*0.4).round()as usize).clamp(1,c.samples-1);
                let n=((top as f64*0.75).round()as usize).clamp(1,quota);
                indices[..top].sort_by_key(|&i|tie(i));
                indices[top..].sort_by_key(|&i|tie(i));
                indices=indices[..n].iter().chain(&indices[top..top+quota-n]).copied().collect();
            }
        }else if c.event!=4{
            indices.sort_by(|&i,&j|marks[j].1.total_cmp(&marks[i].1));
        }
        indices.truncate(quota);
        priority_ns=priority_clock.elapsed().as_nanos()as u64;
        if c.spectrum.is_some(){
            // DEV diagnostic. Same two paths at three successive turn boundaries,
            // no recomputation from the physical environment after the decision point.
            for j in 0..m{
                let before=detail(&rows[j],c);
                for w in &mut rows[j]{w.forward(c.horizon+1,0,j,c,&mut s)?}
                spectrum.push((before,detail(&rows[j],c)));
            }
        }
        let mut increments=vec![0.;m];
        for &k in &indices{
            let mut limit=c.extend;
            if c.hinge{
                // Run both members to each checkpoint. A joint stop changes evaluation depth
                // only; once a member terminates its value is unchanged at all subsequent depths.
                let was=[rows[q0][k].price(c).0,rows[q1][k].price(c).0];
                for h in c.horizon+1..=c.extend{
                    for &j in &[q0,q1]{rows[j][k].forward(h,0,j,c,&mut s)?}
                    let a=&rows[q0][k];let b=&rows[q1][k];
                    if a.done.is_some()&&b.done.is_some()||a.last_event!=b.last_event||
                       ((a.last_event|b.last_event)&(2|4|8)!=0&&h>c.horizon+1){limit=h;break}
                }
                for (j,i)in [q0,q1].into_iter().zip(was){increments[j]+=(rows[j][k].price(c).0-i)/c.samples as f64}
            }
            for j in 0..m{
                if c.hinge&&(j==q0||j==q1){continue}
                let w=&mut rows[j][k];let was=w.price(c).0;
                w.forward(limit,0,j,c,&mut s)?;
                increments[j]+=(w.price(c).0-was)/c.samples as f64;
            }
            allocation.push(k);cutoffs.push(limit);
        }
        for j in 0..m{
            let net=avg(&rows[j],c);
            if c.spectrum.is_some(){increments[j]=net-costs[j]}
            assert!((net-costs[j]-increments[j]).abs()<1e-7);
            prices[j]+=c.mix*increments[j];
            changed.push((j,if j==q0{q1}else{q0},0,net));
        }
        order.sort_by(|&x,&y|prices[x].total_cmp(&prices[y]));
        // Per-ticket priorities are retained to test where refinement was spent.
    }else if c.event>0{
        for &j in order.iter().take(c.short){
            let other=if j==order[0]{order[1]}else{order[0]};
            let target=if c.event==2{0}else{priority(&menu.plans[j].summary,&menu.plans[other].summary)};
            let mut gross=0.;
            for w in &mut rows[j]{
                let was=w.price(c).0;
                w.forward(c.extend,target,j,c,&mut s)?;
                gross+=(w.price(c).0-was)/c.samples as f64;
            }
            let net=avg(&rows[j],c);
            assert!((net-costs[j]-gross).abs()<1e-7);
            prices[j]+=gross*c.mix;
            changed.push((j,other,target,net));
        }
        order.truncate(c.short);
        order.sort_by(|&x,&y|prices[x].total_cmp(&prices[y]));
    }
    let backed=prices.clone();
    // Two estimates of TOTAL cost. Interpolate, never add both. Exact terminal
    // batches retain only their simulated cost, including mortal outcomes.
    if c.anchor>0.{
        for j in 0..m{
            if rows[j].iter().any(|x|x.done.is_none()){
                if let Some(p)=prior[j]{prices[j]+=c.anchor*(p-prices[j])}
            }
        }
        order.sort_by(|&x,&y|prices[x].total_cmp(&prices[y]));
    }
    let winner=order[0];let rival=order[1];
    let names=menu.plans.iter().map(|p|p.path(&menu)).collect::<Vec<_>>();
    let q=menu.plans.iter().enumerate().map(|(j,p)|json!([p.kind,p.estimate,costs[j],prices[j],p.summary])).collect::<Vec<_>>();
    let take:Vec<_>=if c.audit{(0..m).collect()}else{vec![winner,rival]};
    let stats=take.into_iter().map(|j|(j,detail(&rows[j],c))).collect::<Vec<_>>();
    let time=json!([menu.time,menu.index,s.setup,s.gen,s.cloned,s.play,s.mu,s.think,s.index,s.bank.lookup,s.bank.formation]);
    let bank=json!([s.bank.attempts,s.bank.hits,s.bank.rival,s.bank.combinations,s.bank.avoided]);
    let count=json!([menu.tried,menu.expanded,menu.front,menu.guards,menu.forks,menu.cut,s.branch,s.chance,s.edges,
        s.opens,s.inner_edges,s.inner_menus,s.menus,s.queue,s.replay,s.reuse,s.new_actions,s.cap]);
    let spent=timer.elapsed().as_nanos()as u64;
    let plan=&names[winner];
    let schedule=plan.iter().enumerate().map(|(j,&op)|{
        let p=menu.heads.iter().find(|h|h.path==plan[..j]).unwrap();
        (op,p.f.clone())
    }).collect();
    Ok((schedule,json!({"winner":winner,"rival":rival,"base":original[..2],"expanded":changed,
        "menus":names,"q":q,"n":c.samples,"legal":legal,"evidence":stats,"clock":time,"bank":bank,"count":count,"spent":spent,
        "diverse":diversity,"charge":[priority_ns,diagnostic_ns],"shortlist":[all,prior,backed],"spectrum":spectrum,
        "belt":[s.uses,s.belt_ns],"interrupt":[s.extra,s.through,s.over],"sand":[s.escaped,s.sand_extra,sand],
        "nnue":[s.net,s.eval,s.leaf_edges,s.missing],"window":[allocation,cutoffs,marks]})))
}
