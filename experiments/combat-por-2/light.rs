//! Public proposals only. Never supplies the driver with a new observation.
//! Every first action retains its native menu index. No target or card aliasing.
use super::*;
use std::cell::RefCell;
const N:usize=10;
const M:usize=8;
const D:usize=6;
const F:usize=24;
type Feat=[i32;F];
#[derive(Default,Clone,Copy)]
struct Options{mode:usize,cap:usize,depth:usize,detail:bool,inspect:bool,reduce:bool,k:usize,teacher:bool,w:Option<Feat>}
#[derive(Default)]
struct Session{opt:Options,cert:[u64;8],stats:[u64;24],audit:Vec<Value>,plans:Vec<Proposal>,labels:Vec<Vec<Value>>,route:[u64;24],details:Vec<Value>}
thread_local!{static RUN:RefCell<Session>=RefCell::new(Session::default());}
pub(super) fn begin(c:&Value){
    let opt=Options{w:c["weights"].as_array().map(|a|{
        assert_eq!(a.len(),F);
        std::array::from_fn(|i|{let q=a[i].as_i64().unwrap();assert!(q.abs()<=1000000);q as i32})
    }),mode:c["planner"].as_u64().unwrap_or(0) as usize,
        cap:c["expand"].as_u64().unwrap_or(56) as usize,
        depth:c["depth"].as_u64().unwrap_or(5) as usize,detail:c["detail2"]==true,
        inspect:c["inspect"]==true,k:c["k"].as_u64().unwrap_or(6) as usize,teacher:c["teacher"]==true,reduce:c["reduce"]==true};
    assert!(opt.depth<=D && opt.cap>0);
    RUN.with_borrow_mut(|x|*x=Session{opt,..Default::default()});
}
pub(super) fn finish()->Value{
    RUN.with_borrow_mut(|x|json!({"cert":x.cert,"labels":std::mem::take(&mut x.labels),"route":x.route,"routes":std::mem::take(&mut x.details),"stats":x.stats,"audit":std::mem::take(&mut x.audit)}))
}
fn pow(v:&[(String,i32)],s:&str)->i32{v.iter().find(|x|x.0==s).map_or(0,|x|x.1)}
#[derive(Default,Clone,Copy,PartialEq,Eq,Debug)]
struct Target{hp:i32,guard:i32,vul:i32,weak:i32,incoming:i32,hive:bool,imbal:bool}
#[derive(Default,Clone,Copy,PartialEq,Eq,Debug)]
struct State{
    hp:i32,block:i32,e:i32,strength:i32,temporary:i32,free:i32,rage:i32,fnp:i32,
    live:u16,played:u8,used:u8,exh:u8,power:u8,swing:u8,skill:u8,
    discard:u64,burn:u64,hit:i32,wasted:i32,down:i32,targets:[Target;M],
}
#[derive(Default,Clone,Copy,PartialEq,Eq,Debug,serde::Serialize)]
struct Key(u8,u8); // original instance ordinal and original enemy ordinal, both local to this node
const ANY:u8=253;
const END:Key=Key(254,ANY);
const STOP:Key=Key(255,ANY);
#[derive(Clone,Copy)]
struct Card<'a>{tag:&'a str,cost:i32,up:i32,damage:i32,guard:i32,attack:bool,ability:bool,
     exhaust:bool,kind:u8,aim:u8,plain:bool}
impl Default for Card<'_>{
 fn default()->Self{Self{tag:"",cost:0,up:0,damage:0,guard:0,attack:false,ability:false,exhaust:false,kind:0,aim:0,plain:false}}
}
struct Context<'a>{
    cards:[Card<'a>;N],s:State,n:usize,m:usize,threat:i32,enemyhp:i32,
    dex:i32,weak:bool,frail:bool,hazard:bool,exdraw:bool,price:i32,
    counters:bool,shur:i32,kun:i32,fan:i32,nib:i32,ink:i32
}
fn card(c:&CardFact)->Card<'_>{
 let tag=&c.kind[..];
 let mut kind=match tag{
  "StrikeIronclad"|"DefendIronclad"|"Bash"|"Inflame"|"Uppercut"|"BodySlam"|"IronWave"|
  "Anger"|"MoltenFist"|"Rage"|"Tremble"|"SetupStrikeCard"|"Thunderclap"|
  "TwinStrike"|"Bully"|"Dismantle"|"Bloodletting"|"FeelNoPain"|"BloodWall"|
  "Bludgeon"|"Unrelenting"|"FightMe"|"Cleave"|"Clothesline"|"Pummel"|"Carnage"|
  "Immolate"|"ImperfectStrike"|"HeavyBlade"|"Metallicize"|"DemonFormCard"|
  "PerfectedStrike"|"AshenStrike"|"SeeingRed"|"Flex"=>1,
  "PommelStrike"|"ShrugItOff"|"BattleTrance"|"InfernalBlade"|"Offering"|"BurningPact"|
  "TrueGrit"|"SwordBoomerang"|"FlakCannon"|"Florescence"|"Havoc"|"Warcry"|"FiendFire"|
  "WildStrike"|"RecklessCharge"|"PowerThrough"|"Headbutt"|"Corruption"=>2,
  _=>0
 };
 let attack=c.card_type=="Attack";let ability=c.card_type=="Power";
 let aim=match c.target.as_str(){"Enemy"=>1,"AllEnemies"=>2,"Self_"|"None"=>0,_=>{kind=0;0}};
 if c.cost<0 || c.replay!=0 || c.affliction!="None" || !c.enchantments.is_empty() || c.keywords!="None"{kind=0}
 Card{tag,cost:c.cost.max(0),up:(c.level>0)as i32,damage:c.damage,guard:c.block,attack,ability,
     exhaust:matches!(tag,"MoltenFist"|"Pummel"|"Tremble"|"SeeingRed"),kind,aim,
     plain:c.cost_modifiers.is_empty()&&c.cost==c.base_cost as i32}
}
fn context(b:&Board)->Option<Context<'_>>{
 if b.choice.is_some()||b.enemies.len()>M||b.hand.len()>N||b.enemies.is_empty()||!b.play.is_empty(){return None}
 let p=|tag|pow(&b.powers,tag);
 let r=|tag:&str|b.relics.iter().find(|x|x.0==tag).map_or(-1,|x|x.1.unwrap_or(0));
 let mut s=State{hp:b.hp,block:b.block,e:b.energy,live:(1<<b.hand.len())-1,strength:p("Strength"),
    free:p("FreeAttack"),rage:p("Rage"),fnp:p("FeelNoPain"),..Default::default()};
 let mut cards=[Card::default();N];
 let mut threat=0;let mut enemyhp=0;let mut hazard=false;
 for (i,e) in b.enemies.iter().enumerate(){
   if e.hp<=0{continue}
   let incoming=e.attack.map_or(0,|(d,h)|d.max(0)*h as i32);
   threat+=incoming;enemyhp+=e.hp+e.block;
   let hive=pow(&e.powers,"PersonalHive")>0;
   s.targets[i]=Target{hp:e.hp,guard:e.block,vul:pow(&e.powers,"Vulnerable"),
     weak:pow(&e.powers,"Weak"),imbal:pow(&e.powers,"Imbalanced")>0,hive,incoming};
   hazard|=hive || e.powers.iter().any(|(k,_)|matches!(k.as_str(),"Thorns"|"SharpHide"|"CurlUp"|"Intangible"|"Artifact"|"Reactive"|"ModeShift"|"Flight"|"Invincible"));
 }
 for (i,c)in b.hand.iter().enumerate(){
   let x=&mut cards[i];*x=card(c);
   if x.tag=="PerfectedStrike"{
    let strike=|c:&CardFact|c.kind.contains("Strike")as i32;
    let n=b.hand.iter().chain(&b.top).chain(&b.discard).chain(&b.bottom).map(strike).sum::<i32>()
         +b.bag.iter().map(|(c,n)|*n as i32*strike(c)).sum::<i32>();
    x.damage+=n*(2+x.up);
   }
 }
 let counters=b.relics.iter().any(|(_,n)|n.is_some());
 Some(Context{cards,s,n:b.hand.len(),m:b.enemies.len(),threat,enemyhp,
     dex:p("Dexterity"),weak:p("Weak")>0,frail:p("Frail")>0,hazard,
     exdraw:p("DarkEmbrace")>0||r("JossPaper")>=0||p("Corruption")>0,
     counters,shur:r("Shuriken"),kun:r("Kunai"),fan:r("OrnamentalFan"),nib:r("PenNib"),ink:r("InkBottle"),
     price:if b.hp<=threat-b.block{5}else{6}})
}
fn key(v:View,k:usize)->Key{
 match v.menu[k]{
  PlayCard{hand_idx,target}=>Key(hand_idx as u8,target.map_or(ANY,|t|t as u8)),
  EndTurn=>END,_=>STOP
 }
}
impl Context<'_>{
 fn add(&self,mut s:State,Key(i,t):Key)->Option<State>{
   let i=i as usize;
   if i>=self.n||s.live&(1<<i)==0||s.down>0{return None}
   let c=self.cards[i];
   let a=c.tag;let t=t as usize;
   if c.kind!=1 || (c.aim==1 && (t>=self.m||s.targets[t].hp<=0)) ||
      (c.aim!=1 && t!=ANY as usize) || c.exhaust&&self.exdraw ||
      (c.attack&&self.hazard) || (self.ink>=0&&(self.ink+s.played as i32+1)%10==0) {return None}
   let free=c.attack&&s.free>0;
   if c.attack && self.s.free>0 && !free && !c.plain{return None}
   let cost=if free{0}else{c.cost};
   if cost>s.e{return None}
   if free{s.free-=1}
   s.e-=cost;s.live^=1<<i;s.played+=1;
   let up=c.up;
   s.block+=if c.guard>0{(c.guard+self.dex).max(0)*if self.frail{3}else{4}/4}else{0};
   if c.attack{s.block+=s.rage;s.swing+=1;}else if !c.ability{s.skill+=1}
   if c.ability{s.power+=1}
   if c.exhaust{s.exh+=1;s.burn=(s.burn<<4)|(1+i as u64)}
   else if !c.ability{s.discard=(s.discard<<4)|(1+i as u64)}
   let mut j=if c.aim==1{t}else{0};
   let end=if c.aim==1{t+1}else if c.aim==2{self.m}else{0};
   while j<end{
    let e=&mut s.targets[j];j+=1;if e.hp<=0{continue}
    let hits=match a{"TwinStrike"|"FightMe"=>2,"Pummel"=>4+up,"Dismantle" if e.vul>0=>2,_=>1};
    let x=match a{"BodySlam"=>s.block,"Bully"=>c.damage+(2+up)*e.vul,
      "HeavyBlade"=>c.damage+(2+2*up)*s.strength,"AshenStrike"=>c.damage+3*s.exh as i32,_=>c.damage};
    if c.attack{
     let scale=if self.weak{3}else{4}*if e.vul>0{3}else{2};
     let damage=((x+s.strength).max(0)*scale/8)*hits*
           if self.nib>=0&&(self.nib+s.swing as i32)%10==0{2}else{1};
     let before=e.guard+e.hp;
     let absorbed=e.guard.min(damage);e.guard-=absorbed;
     e.hp=(e.hp-damage+absorbed).max(0);s.hit+=damage.min(before);
     s.wasted+=(damage-before).max(0);
     if e.hp==0{s.down+=1;continue}
    }
    e.vul+=match a{"Bash"=>2+up,"Tremble"=>3+up,"Uppercut"=>1+up,
                "Thunderclap"=>1,"MoltenFist"=>e.vul,_=>0};
    if matches!(a,"Uppercut"|"Clothesline"){
     if e.weak==0{e.incoming=e.incoming*3/4}
     e.weak+=1+up+(a=="Clothesline")as i32;
    }
    if a=="FightMe"{e.incoming+=(e.incoming>0)as i32}
   }
   match a{
    "Inflame"=>s.strength+=2+up,"SetupStrikeCard"|"Flex"=>{s.strength+=3+up;s.temporary+=3+up},
    "Rage"=>s.rage+=3+2*up,"FeelNoPain"=>s.fnp+=3+up,
    "Unrelenting"=>s.free+=1,"FightMe"=>s.strength+=3+up,
    "Bloodletting"=>{s.hp-=3;s.e+=2+up},"BloodWall"=>s.hp-=2,"SeeingRed"=>s.e+=2,
    "Metallicize"|"DemonFormCard"=>s.used+=1,_=>()
   }
   if s.hp<=0{return None}
   if c.exhaust{s.block+=s.fnp}
   if c.attack{
    let tick=|v|v>=0&&(v+s.swing as i32)%3==0;
    if tick(self.shur){s.strength+=1}
    if tick(self.fan){s.block+=4}
   }
   Some(s)
 }
 fn value(&self,s:State)->(i32,Feat){
  let mut incoming=0;let mut live=0;let mut guard=s.block;
  let mut pv=0;let mut pw=0;let mut trigger=0;let mut near=0;
  for (e,o) in s.targets[..self.m].iter().zip(&self.s.targets){
   if e.hp<=0{continue}
   live+=1;
   if e.incoming>0&&guard>=e.incoming&&e.imbal{trigger+=1}
   incoming+=e.incoming;guard=(guard-e.incoming).max(0);
   pv+=(e.vul-o.vul).clamp(0,3);pw+=(e.weak-o.weak).clamp(0,3);
   near+=(e.hp<=8)as i32;
  }
  let initial=(self.threat-self.s.block).max(0);let taken=(incoming-s.block).max(0);
  let blocked=initial-taken;
  let lost=self.s.hp-s.hp;
  let spare=(s.block-incoming).clamp(0,20);
  let strength=s.strength-self.s.strength-s.temporary;
  let threat=(initial>=self.s.hp)as i32;
  let save=threat*(taken<s.hp)as i32;
  let scale=if self.enemyhp>75{1}else{0};
  let f=[s.hit,blocked,lost,s.down,pv,pw,strength,s.temporary,s.fnp-self.s.fnp,s.rage-self.s.rage,
     s.used as i32,s.power as i32,spare,s.e.min(6),s.free-self.s.free,s.exh as i32,
     s.swing as i32,s.skill as i32,trigger,save,near,s.hit*scale,blocked*scale,s.wasted.min(18)];
  let h=if live==0{6000+2*s.e-lost*12}else{
    self.price*s.hit+12*(blocked-lost)+44*s.down+83*trigger+500*save+
    (s.block-self.s.block).min(8)+s.e.min(3)+5*pv+3*pw+22*strength+8*(s.fnp-self.s.fnp)+
    25*s.used as i32+2*s.power as i32};
  (h,f)
 }
}

// Bounded exact memoization of scalar utility only. No projection can erase a native action.
// A continuation may only be removed with an additional, positive full-state certificate.
#[derive(Default,Copy,Clone)]
struct Line{ids:[Key;D],len:usize}
#[derive(Copy,Clone)]
struct Best{line:Line,q:i32,f:Feat}
struct Search<'a>{o:Options,c:&'a Context<'a>,path:Line,best:Best,used:usize,root:usize,
    tot:[u64;24],cache:Vec<(State,i32,Feat)>,lines:Vec<Best>}
impl Search<'_>{
 fn eval(&mut self,s:State)->(i32,Feat){
    let calc=||{
        let (h,f)=self.c.value(s);
        if let Some(w)=&self.o.w{
          let delta=w.iter().zip(&f).map(|(&a,&b)|a as i64*b as i64).sum::<i64>()/256;
          if h<5000{return (h+delta.clamp(-360,360)as i32,f)}
        }
        (h,f)
    };
    if !self.o.reduce{return calc()}
    let tic=Instant::now();
    self.tot[7]+=1;
    let mut saved=None;
    if s.played>=3&&s.down==0&&!self.c.hazard {
      if let Some(&(_,q,f))=self.cache.iter().find(|(u,_,_)|*u==s){saved=Some((q,f));self.tot[8]+=1}
    }
    self.tot[10]+=por::ns(tic);
    if let Some(q)=saved{return q}
    let value=calc();
    if s.played>=3&&self.cache.len()<40{self.cache.push((s,value.0,value.1))}
    value
 }
 fn dfs(&mut self,s:State,k:Key,cap:usize){
    self.used+=1;self.tot[5]+=1;
    let n=self.path.len;
    self.path.ids[n]=k;self.path.len+=1;
    let (q,f)=self.eval(s);
    if self.o.mode==2{self.lines.push(Best{line:self.path,q,f})}
    if q>self.best.q{self.best=Best{line:self.path,q,f}}
    if n+1<self.o.depth && s.down==0 && s.live!=0{
     'scan:for i in 0..self.c.n{
      if s.live&(1<<i)==0{continue}
      let aimed=self.c.cards[i].aim==1;
      for t in 0..if aimed{self.c.m}else{1}{
       let a=Key(i as u8,if aimed{t as u8}else{ANY});
       if let Some(child)=self.c.add(s,a){
        if self.used>=cap{self.tot[6]+=1;break 'scan}
        self.dfs(child,a,cap)
       }
      }
     }
    }
    self.path.len=n;
 }
}
pub(super) fn rank(v:View,stage:usize,path:&[usize])->Vec<usize>{
 let mut wide=por::rank(v,stage,path);
 let o=RUN.with_borrow(|x|x.opt);
 if stage==1{RUN.with_borrow_mut(|x|x.plans.clear())}
 if stage!=1&&stage!=3 || o.mode==0 || wide.len()<2 || path.len()>12{return wide}
 let tic=Instant::now();
 let b=v.combat.unwrap();
 let Some(c)=context(b)else{RUN.with_borrow_mut(|x|x.stats[19]+=1);return wide};
 let empty=Best{q:i32::MIN,line:Line::default(),f:[0;F]};
 let mut w=Search{o,c:&c,best:empty,path:Line::default(),used:0,root:0,tot:[0;24],cache:Vec::new(),lines:Vec::new()};
 let mut scores=Vec::with_capacity(wide.len());let mut slots=Vec::with_capacity(wide.len());
 let keep=wide[0];w.tot[0]=1;w.tot[1]=(stage==1)as u64;w.tot[2]=wide.len()as u64;
 let mut diag=Vec::new();
 let branches=wide.iter().filter(|&&a|c.add(c.s,key(v,a)).is_some()).count();
 let unit=(o.cap/branches.max(1)).max(1);
 for (p,&i)in wide.iter().enumerate(){
  let k=key(v,i);w.root=i;w.best=empty;w.cache.clear();w.used=0;
  if k==END{
    let(q,f)=w.eval(c.s);w.best=Best{line:Line::default(),q,f};
  }else if let Some(s)=c.add(c.s,k){
    w.dfs(s,k,unit);w.tot[3]+=1;
  }else{
    w.tot[4]+=1;
    if (k.0 as usize)<c.n && c.cards[k.0 as usize].kind==2{w.tot[18]+=1}
  }
  if w.best.q>i32::MIN{slots.push(p);scores.push((std::cmp::Reverse(w.best.q),p,i))}
  if o.detail && (stage==1||o.inspect){
   diag.push(json!([i,p,k,w.best.q,&w.best.line.ids[..w.best.line.len],w.best.f,w.used]));
  }
 }
 scores.sort_unstable();
 for (p,(_,_,i))in slots.into_iter().zip(scores){wide[p]=i}
 w.tot[9]=(keep!=wide[0])as u64;
 if o.mode==2{
   assert_eq!(stage,1);
   let choices=choose(&c,&w.lines,v,o.k);
   RUN.with_borrow_mut(|r|r.plans=choices);
 }
 w.tot[11]=por::ns(tic);
 RUN.with_borrow_mut(|x|{
  for (n,b)in w.tot.iter().enumerate(){x.stats[n]+=*b}
  if !diag.is_empty(){x.audit.push(json!([stage,path,diag,&wide]))}
 });
 wide
}
// Projection checks against actual deterministic edges, prior to any child ranking.
pub(super) fn differential(v:View,k:usize,after:View){
 let o=RUN.with_borrow(|s|s.opt);if !o.inspect{return}
 let (Some(b),Some(z))=(v.combat,after.combat)else{return};
 let Some(c)=context(b)else{return};
 let key=key(v,k);
 let Some(y)=c.add(c.s,key)else{return};
 let a=c.cards[key.0 as usize];
 let mut expected=b.hand.clone();expected.remove(key.0 as usize);
 let simple=matches!(a.tag,"StrikeIronclad"|"DefendIronclad"|"Bash")&&a.plain&&!c.counters&&
    !c.hazard&&b.powers.is_empty()&&b.relics.iter().all(|x|matches!(x.0.as_str(),"BurningBlood"|"Anchor"|"Strawberry"|"NeowsTalisman"|"ScrollBoxes"|"WingedBoots"|"SmallCapsule"|"Kaleidoscope"))&&
    b.enemies.iter().all(|e|e.powers.is_empty())&&y.down==0;
 let wrong=[
    y.e!=z.energy,y.block!=z.block,y.hp!=z.hp,y.strength!=pow(&z.powers,"Strength"),
    y.targets[..c.m].iter().zip(&z.enemies).any(|(t,e)|t.hp!=e.hp||t.guard!=e.block||t.vul!=pow(&e.powers,"Vulnerable")||t.weak!=pow(&e.powers,"Weak"))||c.m!=z.enemies.len(),
    expected!=z.hand];
 RUN.with_borrow_mut(|r|{
    r.stats[12]+=1;r.stats[13]+=wrong.iter().any(|x|*x)as u64;
    r.stats[14]+=simple as u64;r.stats[15]+=(simple&&wrong.iter().any(|x|*x))as u64;
    if simple&&wrong.iter().any(|x|*x)||r.stats[12]<=8||wrong.iter().any(|x|*x)&&r.stats[13]<=8{
       r.audit.push(json!(["check",a.tag,simple,wrong,b,z,k]))
    }
 });
}
include!("cert.rs");
include!("routes.rs");
