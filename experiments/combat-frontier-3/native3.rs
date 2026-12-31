mod allocation;
mod project;
use allocation::{Supply,Bid};
use std::collections::BTreeMap;
use std::rc::Rc;
fn mix(x:u64)->u64{
    let x=x.wrapping_add(0x9e3779b97f4a7c15);
    let x=(x^(x>>30)).wrapping_mul(0xbf58476d1ce4e5b9);
    let x=(x^(x>>27)).wrapping_mul(0x94d049bb133111eb);
    x^(x>>31)
}
#[derive(Clone,Copy)]
struct Config{salt:u64,cols:usize,common:bool,layers:u8,scenes:usize,limit:usize,report:bool}
struct Stage{d:Driver,f:Frame,layer:u8}
#[derive(Default)]
struct Count{
    edges:usize, leaves:usize, menus:usize, candidates:usize, hits:usize,
    sim_ns:u64, proj_ns:u64, menu_ns:u64, renewal:usize, skipped:usize,
}
struct Plan<'a>{
    anchor:&'a Board, cfg:Config, t:Count, root:Vec<Value>, ends:Vec<Value>,
    memo:BTreeMap<Vec<u8>,f64>, path:Vec<usize>
}
impl Config{
    fn read(q:&Value)->Self{
        let par=|k:&str,d:u64|q[k].as_u64().unwrap_or(d);
        Self{salt:par("salt",301958007),cols:par("cols",5)as usize,common:q["common"]==true,
          layers:par("layers",2)as u8,scenes:par("scenes",2)as usize,limit:par("limit",12)as usize,report:q["report"]==true}
    }
}
fn index(f:&Frame)->Vec<usize>{
    let v=f.view();
    let mut pool=Vec::new();
    for (i,a) in v.menu.iter().enumerate(){
        if v.masked==Some(i)||matches!(a,DiscardPotion{..}){continue}
        pool.push(i);
    }
    if pool.is_empty(){pool.extend((0..v.menu.len()).filter(|&i|v.masked!=Some(i)))}
    pool
}
fn menu_code(s:&Stage)->Vec<u8>{
    let mut x=serde_json::to_vec(&visible(&s.f)).unwrap();x.push(s.layer);x
}
impl Supply for Plan<'_>{
    type State=Stage; type Act=usize; type Menu=Rc<Vec<usize>>;
    fn menu(&mut self,s:&Stage)->Self::Menu{
        let timer=Instant::now();
        let mut options=index(&s.f);
        if s.layer!=0 && options.len()>self.cfg.limit{
            let end=options.iter().find(|&&j|matches!(s.f.view().menu[j],EndTurn)).copied();
            self.t.skipped+=options.len()-self.cfg.limit;
            options.truncate(self.cfg.limit);
            if let Some(e)=end{if !options.contains(&e){*options.last_mut().unwrap()=e}}
        }
        self.t.menus+=1;self.t.candidates+=options.len();
        self.t.menu_ns+=timer.elapsed().as_nanos()as u64;
        Rc::new(options)
    }
    fn continuation(&mut self,s:&Stage)->Option<f64>{
        let b=s.f.view().combat.unwrap();
        let key=menu_code(s);
        if let Some(&p)=self.memo.get(&key){self.t.hits+=1;return Some(p)}
        if (s.layer>=self.cfg.layers||b.turn!=self.anchor.turn) && (b.choice.is_none()||s.layer>=self.cfg.layers+2) {
            let t=Instant::now();
            let v=project::forecast(b,self.anchor,&self.cfg);
            self.t.proj_ns+=t.elapsed().as_nanos()as u64;
            self.t.leaves+=1;
            if self.cfg.report{self.ends.push(json!({"path":self.path,"h":b.hp,"turn":b.turn,"energy":b.energy,
               "left":b.enemies.iter().map(|e|e.hp).collect::<Vec<_>>(),"block":b.block,
               "bag":b.bag.iter().map(|(u,n)|(&u.kind,n)).collect::<Vec<_>>(),
               "top":b.top.iter().map(|x|&x.kind).collect::<Vec<_>>(),"powers":b.powers,
               "now":v.now,"later":v.later,"samples":v.samples,"total":v.value,"focus":v.focuses,"joint":v.front}));}
            self.memo.insert(key,v.value);return Some(v.value)
        }
        None
    }
    fn remember(&mut self,s:&Stage,b:&Bid<usize>){self.memo.insert(menu_code(s),b.total);}
    fn trace(&mut self,s:&Stage,b:&Bid<usize>){
        if s.layer==0{self.root.push(json!([b.act,b.paid,b.total,format!("{:?}",s.f.view().menu[b.act])]))}
    }
    fn prefer(&self,_:&Stage,x:&Bid<usize>,y:&Bid<usize>)->bool{
        let rank=|u:&Bid<usize>|((u.total*1e7).round()as i64,(u.paid*1e7).round()as i64,u.act);
        rank(x)<rank(y)
    }
    fn observations(&mut self,s:&Stage,a:usize,mut offer:impl FnMut(&mut Self,f64,f64,Option<&Stage>)){
        let b=s.f.view().combat.unwrap();
        self.path.push(a);
        let n=self.cfg.scenes;
        for k in 0..n{
            let st=Instant::now();
            let (mut d,f)=fresh(&s.d,mix(self.cfg.salt^((s.layer as u64+1)<<32)^k as u64));
            assert_eq!(f.view().combat,Some(b));assert_eq!(f.view().menu,s.f.view().menu);
            let g=advance(&mut d,&f,a);
            self.t.edges+=1;
            let next=g.view().combat;
            let hp=next.map_or(g.view().run.hp,|h|h.hp);
            let death=d.environment().outcome()==Some(Outcome::Death)||hp<=0;
            let done=next.is_none()||d.environment().outcome().is_some();
            let paid=(b.hp-hp.max(0))as f64;
            self.t.sim_ns+=st.elapsed().as_nanos()as u64;
            if done||death{offer(self,1./n as f64,paid+if death{30.}else{0.},None);}
            else{
                if next.unwrap().turn!=b.turn{self.t.renewal+=1}
                offer(self,1./n as f64,paid,Some(&Stage{d,f:g,layer:s.layer+1}));
            }
        }
        self.path.pop();
    }
}
fn decide(d:&Driver,f:&Frame,cfg:Config)->(usize,Value){
    let t=Instant::now();
    let (sim,same)=fresh(d,0x34225);
    assert_eq!(visible(f),visible(&same));
    let b=f.view().combat.unwrap();
    let mut plan=Plan{anchor:b,cfg,root:vec![],ends:vec![],path:vec![],t:Count::default(),memo:BTreeMap::new()};
    let best=allocation::allocate(&mut plan,&Stage{d:sim,f:same,layer:0});
    let time=t.elapsed().as_nanos()as u64;
    let z=plan.t;
    (best.act,json!({"rank":plan.root,"detail":plan.ends,"value":best.total,"work":[z.edges,z.leaves,z.menus,z.candidates,z.hits,z.renewal,z.skipped],
       "time":[time,z.sim_ns,z.proj_ns,z.menu_ns]}))
}
fn play3(q:&Value)->Value{
    let start=Instant::now();
    let mut d=Driver::new(q["seed"].as_u64().unwrap()as u32);let mut f=d.observe();
    for i in q["prefix"].as_array().unwrap(){f=advance(&mut d,&f,i.as_u64().unwrap() as usize)}
    let at=q["at"].as_u64().map(|n|n as usize);
    let opts=&q["options"];
    let prefix_ns=start.elapsed().as_nanos()as u64;
    let mut log=Vec::new();let mut tape=Vec::new();
    let mut game=0u64;let mut count=0;
    let enter=f.view().combat.unwrap().hp;
    for z in 0..180{
        if at==Some(z){
            let (dd,ff)=fresh(&d,q["ticket"].as_u64().unwrap());
            assert_eq!(visible(&ff),visible(&f));d=dd;f=ff;
        }
        let v=f.view();let b=v.combat.unwrap();
        let mut cfg=Config::read(opts);
        cfg.report|=q["detail_at"].as_u64()==Some(z as u64);
        let (a,mut note)=if let Some(i)=q["force"][z].as_u64(){(i as usize,json!({"forced":true}))}else{
            let p=decide(&d,&f,cfg);
            if q["check"]==true{
                let (test,h)=fresh(&d,mix(0x8112+z as u64));
                let copy=decide(&test,&h,cfg);
                assert_eq!(p.0,copy.0);
                for key in ["rank","value","work","detail"]{assert_eq!(p.1[key],copy.1[key])}
                count+=1;
            }
            p
        };
        note["a"]=json!(a);note["turn"]=json!(b.turn);note["hp"]=json!(b.hp);
        if cfg.report||q["save"]==true{note["state"]=visible(&f);}
        log.push(note);tape.push(a);
        let t=Instant::now();f=advance(&mut d,&f,a);
        game+=t.elapsed().as_nanos()as u64;
        let left=f.view().combat;
        let win=d.environment().outcome()!=Some(Outcome::Death);
        if left.is_none()||!win||d.environment().outcome().is_some(){
            return json!({"log":log,"tape":tape,"entry":enter,"won":win,"settled":if win{f.view().run.hp}else{0},
              "restore":prefix_ns,"moves_ns":game,"checks":count});
        }
        if q["stop"].as_u64()==Some(z as u64+1){
            return json!({"log":log,"tape":tape,"partial":true,"checks":count})
        }
    }
    json!({"error":"limit","tape":tape,"log":log})
}
