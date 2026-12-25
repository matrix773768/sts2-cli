//! Public hand programs. A proposal orders work only. All transitions and stopping
//! boundaries are the parent Driver's; no projected board goes to a value head.
use super::*;
type Ids = ([Option<sts2_core::CardUid>;10],[Option<sts2_core::CreatureUid>;8]);
const END:u8=15;
const NA:u8=255;
#[link(name="kernel32")]
extern "system" {
    fn QueryThreadCycleTime(thread:isize,cycles:*mut u64)->i32;
    fn GetThreadTimes(thread:isize,born:*mut u64,end:*mut u64,k:*mut u64,u:*mut u64)->i32;
}
pub(super) fn ticks()->(u64,u64){
    let (mut a,mut b,mut k,mut u,mut p)=(0,0,0,0,0);
    unsafe{
        assert_ne!(GetThreadTimes(-2,&mut a,&mut b,&mut k,&mut u),0);
        assert_ne!(QueryThreadCycleTime(-2,&mut p),0);
    }
    ((k+u)*100,p)
}
#[derive(Default,Copy,Clone)]
pub(super) struct Options{
    pub mode:usize,pub comparison:u64,pub counters:bool,pub detail:bool,pub tie:bool,pub measure:bool,k:usize,pub work:usize
}
impl Options {
    pub(super) fn get(c:&Value)->Self{
        Self{comparison:c["nlink"].as_u64().unwrap_or(0),mode:c["night"].as_u64().unwrap_or(0)as usize,counters:c["nticks"]==true,
             detail:c["ndetail"]==true,tie:c["ntie"]==true,measure:c["npoints"]==true,k:c["nlines"].as_u64().unwrap_or(12).min(128)as usize,
             work:c["nwork"].as_u64().unwrap_or(768).min(20000)as usize}
    }
}
pub(super) fn frame(v:View,_d:&Driver,t:usize)->Value{
    json!({"step":t,"board":v.combat,"masked":v.masked,"legal":v.menu.iter().map(|a|format!("{a:?}")).collect::<Vec<_>>()})
}
fn stacks(t:&[(String,i32)],a:&str)->i32{t.iter().find(|x|x.0==a).map_or(0,|x|x.1)}
fn relic(b:&Board,a:&str)->i32{b.relics.iter().find(|x|x.0==a).map_or(-1,|x|x.1.unwrap_or(0))}
/// State for a bounded resource projection, NOT a semantic transposition key.
/// Mask positions 0..9 are distinct physical hand slots; 10..14 are potions.
/// Multiple orders may project to one score; pruning is only for nominations.
#[derive(Clone,Copy,PartialEq,Eq,Debug,Default,serde::Serialize)]
struct Resources{
    mask:u16,e:i32,hp:i32,damage:i32,block:i32,strength:i32,dex:i32,vul:i32,
    weak:i32,swings:i32,cards:i32,free:i32,rage:i32,fnp:i32,exh:i32,artifact:i32
}
#[derive(Clone,Copy,Default)]
struct Prefix{r:Resources,path:u64,depth:u8,first:u8,prev:usize}
impl Prefix{
    fn extend(&self,i:u8,r:Resources)->Self{
        Self{r,path:self.path|((i as u64)<<(4*self.depth)),depth:self.depth+1,first:if self.depth==0{i}else{self.first},prev:0}
    }
    fn route(&self)->Vec<u8>{(0..self.depth).map(|j|((self.path>>(j*4))&15)as u8).collect()}
}
#[derive(Clone,Copy,Default)]
struct Effect<'a>{
    name:&'a str,order:u8,base:i32,block:i32,cost:i32,up:i32,hits:i32,
    pot:bool,attack:bool,spent:bool,reveal:bool
}
struct BoardModel<'a>{
    init:Resources,abilities:Vec<Effect<'a>>,hp:i32,threat:i32,foe_weak:bool,weak:bool,frail:bool,tender:bool,
    nib:i32,kunai:i32,shuriken:i32,fan:i32,ink:i32,ori:bool,unsupported:usize,phrog:bool,vigor:i32
}
fn card(c:&CardFact,order:u8)->Option<Effect<'_>>{
    if c.cost<0 || c.replay!=0 || c.affliction!="None" || !c.enchantments.is_empty() || c.keywords!="None" {return None}
    let a=c.kind.as_str();let up=(c.level>0) as i32;
    let hits=match a {
        "SwordBoomerang"=>3+up, "Pummel"=>4+up, "TwinStrike"|"FightMe"=>2,
        "StrikeIronclad"|"Stomp"|"MoltenFist"|"ThrummingHatchet"|"Cleave"|"Bash"|"Uppercut"|
        "IronWave"|"Thunderclap"|"BloodWall"|"DefendIronclad"|"BodySlam"|"Anger"|"Bludgeon"|
        "Carnage"|"Inflame"|"Metallicize"|"Rage"|"Flex"|"Clothesline"|"HeavyBlade"|"SetupStrikeCard"|
        "Headbutt"|"Dismantle"|"SeeingRed"|"Unrelenting"|"Bloodletting"|"Bully"|"FeelNoPain"|"Tremble"|
        "PommelStrike"|"ShrugItOff"|"BattleTrance"|"Offering"|"Warcry"|"BurningPact"|"TrueGrit"=>1,
        _=>return None,
    };
    let reveal=matches!(a,"PommelStrike"|"ShrugItOff"|"BattleTrance"|"Offering"|"Warcry"|"BurningPact"|"TrueGrit"|"Headbutt");
    Some(Effect{name:a,order,up,base:c.damage,block:c.block,cost:c.cost,hits,attack:c.card_type=="Attack",pot:false,
        spent:matches!(a,"MoltenFist"|"Pummel"|"Tremble"|"SeeingRed"),reveal})
}
impl<'a> BoardModel<'a>{
    fn new(v:View<'a>,safer:bool,multi:bool)->Result<Self,&'static str>{
        let b=v.combat.unwrap();
        if b.choice.is_some()||!b.play.is_empty(){return Err("choice")}
        if b.hand.is_empty()||b.hand.len()>10||b.potions.len()>5{return Err("shape")}
        if b.enemies.is_empty()||b.enemies.len()>if multi{4}else{1}||b.enemies.iter().all(|e|e.hp<=0)||!multi&&b.enemies[0].hp<=0{return Err("targets")}
        for foe in &b.enemies {
        // Leave discontinuous and unmodelled reactions to the complete native parent.
        if foe.kind.contains("Eel")||foe.kind.contains("Lagavulin")||
            foe.powers.iter().any(|(k,_)|matches!(k.as_str(),"Thorns"|"SharpHide"|"Invincible"|"ModeShift"|
             "Intangible"|"CurlUp"|"Flight"|"Reactive"|"PersonalHive"|"Dormant"|"Sleep"|"Asleep"|"Rebirth"|"Plating"|"Imbalanced"))
            {return Err("mechanism")}
        if safer && (foe.powers.iter().any(|(k,n)|*n!=0 && matches!(k.as_str(),
            "Skittish"|"CrabRage"|"HardToKill"|"BackAttackRight"|"BackAttackLeft"|"HardenedShell"|"Flutter"|"Slippery"|"Slow"|"Buffer"|"PlatedArmor"|"Enrage"|"CurlUp"|"VitalSpark"))
            || b.relics.iter().any(|(k,_)|matches!(k.as_str(),"Kusarigama"|"PaelsLegion"|"IntimidatingHelmet"|"LetterOpener"|"Vambrace"))
            || b.powers.iter().any(|(k,n)|*n!=0 && matches!(k.as_str(),"NoDraw"|"Rupture"|"DemonForm"|"Cruelty"|"Shrunk"|"Shrink"))){
             return Err("reactive")
        }
        }
        let foe=b.enemies.iter().find(|e|e.hp>0).unwrap();
        let k=|name|stacks(&b.powers,name);
        if k("Corruption")>0 || k("DoubleTap")>0 || k("DarkEmbrace")>0||k("NoBlock")>0{return Err("chain")}
        let mut abilities=Vec::new();let mut unsupported=0;
        let mut mentioned=0u16;
        for (n,m)in v.menu.iter().enumerate(){
            if Some(n)==v.masked{continue}
            match *m{
                PlayCard{hand_idx:i,..} if i<b.hand.len() => {
                    if mentioned&(1<<i)==0{
                        if let Some(x)=card(&b.hand[i],i as u8){abilities.push(x)}else{unsupported+=1}
                    }
                    mentioned|=1<<i;
                }
                DrinkPotion{potion_slot:i,..} if i<b.potions.len()=>{
                    if mentioned & (1<<(10+i))!=0{continue}
                    mentioned|=1<<(10+i);
                    let s=b.potions[i].as_str();
                    if matches!(s,"BlockPotion"|"StrengthPotion"|"EnergyPotion"|"DexterityPotion"|"VulnerablePotion"|"FirePotion"|"FlexPotion"|"SwiftPotion"){
                        abilities.push(Effect{pot:true,order:10+i as u8,name:s,reveal:s=="SwiftPotion",..Default::default()});
                    }else{unsupported+=1}
                }
                _=>{}
            }
        }
        // Newly affordable cards: include only ordinary energy-gated upgrades of the same segment.
        for(i,c)in b.hand.iter().enumerate(){
            if mentioned&(1<<i)==0 && (c.cost>b.energy||c.kind=="Stomp"){
                if let Some(x)=card(c,i as u8){abilities.push(x)}
            }
        }
        if abilities.is_empty(){return Err("unmapped")}
        if safer{
            let add=((relic(b,"StrikeDummy")>=0)as i32)*3+((relic(b,"FakeStrikeDummy")>=0)as i32);
            for x in &mut abilities{
                if x.attack{
                    if b.hand[x.order as usize].tags=="CardTags(1)"{x.base+=add}
                    if relic(b,"MiniatureCannon")>=0 && x.up!=0{x.base+=3}
                }
            }
        }
        let p=|name|stacks(&foe.powers,name);
        let init=Resources{e:b.energy,hp:b.hp,block:b.block,strength:k("Strength"),dex:k("Dexterity"),
            vul:p("Vulnerable"),weak:p("Weak"),free:k("FreeAttack"),rage:k("Rage"),fnp:k("FeelNoPain"),
            artifact:p("Artifact"),..Default::default()};
        Ok(Self{init,abilities,phrog:safer && relic(b,"PaperPhrog")>=0,
          vigor:if safer{k("Vigor").max(0)}else{0},hp:foe.hp+foe.block,threat:foe.attack.map_or(0,|(x,n)|x.max(0)*n as i32),
          weak:k("Weak")>0,foe_weak:p("Weak")>0,frail:k("Frail")>0,tender:k("Tender")>0,nib:relic(b,"PenNib"),
          kunai:relic(b,"Kunai"),shuriken:relic(b,"Shuriken"),fan:relic(b,"OrnamentalFan"),ink:relic(b,"InkBottle"),
          ori:relic(b,"Orichalcum")>=0,unsupported})
    }
    fn apply(&self,mut s:Resources,c:Effect)->Option<(Resources,bool)>{
        let i=c.order;
        if s.mask&(1<<i)!=0||s.damage>=self.hp{return None}
        s.mask|=1<<i;
        let a=c.name;let up=c.up;
        if c.pot{
            match a{
                "BlockPotion"=>s.block+=12,"FirePotion"=>s.damage+=20,
                "EnergyPotion"=>s.e+=2,"StrengthPotion"=>s.strength+=2,"DexterityPotion"=>s.dex+=2,
                "FlexPotion"=>s.strength+=5,"VulnerablePotion"=>if s.artifact>0{s.artifact-=1}else{s.vul+=3},
                _=>{}
            }
            return Some((s,c.reveal))
        }
        let mut cost=if a=="Stomp"{(c.cost-s.swings).max(0)}else{c.cost};
        if s.free>0 && c.attack{s.free-=1;cost=0}
        if cost>s.e{return None}
        s.e-=cost;s.cards+=1;
        if c.block>0{s.block+=(c.block+s.dex).max(0)*(if self.frail{3}else{4})/4;}
        if c.attack{
            s.swings+=1;s.block+=s.rage;
            let hits=if a=="Dismantle" && s.vul>0{2}else{c.hits};
            let x=match a{
              "BodySlam"=>s.block,"Bully"=>c.base+(2+up)*s.vul,
              "HeavyBlade"=>c.base+(2+2*up)*s.strength,_=>c.base};
            let d=(x+s.strength+if s.swings==1{self.vigor}else{0}).max(0);
            let mut numer=if self.weak{3}else{4};
            if self.nib>=0&&(self.nib+s.swings)%10==0{numer*=2}
            numer*=if s.vul>0{if self.phrog{7}else{6}}else{4};
            s.damage+=hits*(d*numer/16);
            let third=|n|n>=0&&(n+s.swings)%3==0;
            if third(self.shuriken){s.strength+=1}
            if third(self.kunai){s.dex+=1}
            if third(self.fan){s.block+=4}
        }
        let vul=match a{
            "Bash"=>2+up,"Thunderclap"=>1,"Uppercut"=>1+up,"Tremble"=>3+up,
            "MoltenFist"=>s.vul,_=>0};
        if vul>0{if s.artifact>0{s.artifact-=1}else{s.vul+=vul}}
        match a{
            "Inflame"=>s.strength+=2+up,"Flex"|"SetupStrikeCard"|"FightMe"=>s.strength+=3+up,
            "Uppercut"|"Clothesline"=>if s.artifact>0{s.artifact-=1}else{s.weak+=1+up+(a=="Clothesline")as i32},
            "Rage"=>s.rage+=3+2*up,"FeelNoPain"=>s.fnp+=3+up,
            "Unrelenting"=>s.free+=1,"Bloodletting"=>{s.hp-=3;s.e+=2+up},
            "BloodWall"=>s.hp-=2,"SeeingRed"=>s.e+=2,_=>{}
        }
        if c.spent{s.exh+=1;s.block+=s.fnp}
        if self.tender{s.strength-=1;s.dex-=1}
        if s.hp<=0{return None}
        Some((s,c.reveal||self.ink>=0&&(self.ink+s.cards)%10==0))
    }
}

#[derive(Clone,Copy,Default)]
struct Nominee{node:Prefix,targets:u32,lines:[Opponent;4],score:i32,barrier:bool,kill:bool,saved:i32,paid:i32}
impl BoardModel<'_>{
    fn label(&self,n:Prefix,barrier:bool)->Nominee{
        let r=n.r;
        let kill=r.damage>=self.hp;
        let paid=(r.mask>>10).count_ones()as i32;
        let incoming=if !self.foe_weak&&r.weak>0{self.threat*3/4}else{self.threat};
        let shield=if self.ori&&r.block==0{6}else{r.block};
        let lost=self.init.hp-r.hp+if kill{0}else{(incoming-shield).max(0)};
        let saved=self.threat-lost;
        let score=if kill {
            100000+(r.hp-self.init.hp)*200-paid*1000-(n.depth as i32)*4+r.damage.min(self.hp+3)
        }else{
            13*r.damage.min(self.hp)+56*saved-365*paid+26*(r.vul-1).clamp(0,2)+
            (r.strength-self.init.strength)*39+18*r.e+if barrier{70+25*r.e}else{0}
        };
        Nominee{node:n,targets:0,lines:Default::default(),score,barrier,kill,saved,paid}
    }
    fn programs(&self,o:Options,m:&mut Meter)->Vec<Nominee>{
        // Sparse subset DP. For each mask visit every retained resource point by increasing depth.
        // Equal projections retain alternate first cards and short suffixes. The full engine still
        // considers other orders; no game-state equivalence is inferred from the sketch.
        let mut pool=Vec::with_capacity(o.work.min(256)+1);
        let mut endings=Vec::with_capacity(o.work.min(256)+1);
        let init=Prefix{r:self.init,first:NA,..Default::default()};
        pool.push(init);endings.push(self.label(init,false));
        let largest=self.abilities.iter().map(|x|x.order).max().unwrap_or(0);
        let mut heads=vec![0usize;1usize<<(largest+1)];
        let mut h=0;
        'limit:while h<pool.len(){
            let z:Prefix=pool[h];h+=1;
            for x in &self.abilities{
                if x.pot&&z.r.mask>>10!=0{continue}
                let Some((r,barrier))=self.apply(z.r,*x) else{continue};
                m.steps+=1;
                let child=z.extend(x.order,r);let v=self.label(child,barrier);
                endings.push(v);
                if m.steps>=o.work{m.truncated=1;break 'limit}
                if v.kill||barrier{continue}
                let mut j=heads[r.mask as usize];let mut same=0;
                while j>0{
                    let a=pool[j];
                    if a.r==r && a.first==child.first{same+=1;}
                    j=a.prev;
                }
                if same>=2{m.same+=1;continue}
                let prev=heads[r.mask as usize];heads[r.mask as usize]=pool.len();
                pool.push(Prefix{prev,..child});
            }
        }
        m.visited=h;m.states=pool.len();m.unsupported=self.unsupported;
        m.endings=endings.len();
        m.reveals=endings.iter().filter(|x|x.barrier).count();
        m.kills=endings.iter().filter(|x|x.kill).count();
        // An explicit damage/block envelope for each number of potions, plus the stopping choice at every node.
        let mut order:Vec<usize>=Vec::new();
        let mut add=|i|{if !order.contains(&i)&&order.len()<o.k{order.push(i)}};
        let mut ids=(0..endings.len()).collect::<Vec<_>>();
        ids.sort_unstable_by_key(|&i|(std::cmp::Reverse(endings[i].score),i));
        for &i in &ids{if endings[i].kill{add(i)}else{break}}
        add(ids[0]);
        for paid in 0..=1 {
            for target in [0,self.threat/2,self.threat,self.threat+1] {
                if let Some((i,_))=endings.iter().enumerate().filter(|(_,z)|!z.barrier && z.paid==paid &&
                      (z.node.r.block>=target || z.kill))
                      .max_by_key(|(i,z)|(z.node.r.damage,z.score,std::cmp::Reverse(*i))){add(i)}
            }
        }
        if let Some(&i)=ids.iter().find(|&&i|endings[i].barrier){add(i)}
        add(0);
        let mut first=0u16;
        for &i in &ids{
            let j=endings[i].node.first;
            if j!=NA && first&(1<<j)==0{add(i);first|=1<<j}
        }
        for &i in ids.iter().take(o.k){add(i)}
        m.sent=order.len();
        order.into_iter().map(|i|endings[i]).collect()
    }
}
#[derive(Default,serde::Serialize)]
struct Meter{
    steps:usize,visited:usize,states:usize,same:usize,truncated:usize,unsupported:usize,
    endings:usize,reveals:usize,kills:usize,sent:usize,tracked:usize,changed:usize,
    scheduled:usize,rejected:usize,stops:usize,matched:usize,setup_ns:u64,route_ns:u64
}
struct Route{row:Nominee,keys:Vec<u8>,path:Vec<usize>,live:bool}
pub(super) struct Program{
    o:Options,m:Meter,source:Option<Ids>,plans:Vec<Route>,why:&'static str,edges:Vec<Value>,stops:Vec<Value>,steps:Vec<(usize,usize,u64)>,prefixes:Vec<Vec<usize>>,points:Vec<Value>,point:Value,
}
fn index(v:View,action:usize,old:&Ids,actual:&Ids)->u8{
    if Some(action)==v.masked{return NA}
    let enemy=|target:Option<usize>|->Option<u8>{
        if let Some(t)=target{
            let id=actual.1.get(t).copied().flatten()?;
            old.1.iter().position(|x|*x==Some(id)).map(|k|16*k as u8)
        }else{Some(0)}
    };
    match v.menu[action]{
        PlayCard{hand_idx,target}=>{
            let Some(id)=actual.0.get(hand_idx).copied().flatten()else{return NA};
            let Some(j)=old.0.iter().position(|x|*x==Some(id)) else{return NA};
            enemy(target.map(|x|x as usize)).map_or(NA,|g|j as u8+g)
        },
        DrinkPotion{potion_slot,target} if potion_slot<5=>{
            enemy(target.map(|x|x as usize)).map_or(NA,|g|10+potion_slot as u8+g)
        }
        EndTurn=>END,
        _=>NA
    }
}
impl Program{
    pub(super) fn new(o:Options,d:&Driver,v:View,ranked:&[usize],_limit:usize)->Self{
        let mut res=Self{o,m:Default::default(),source:None,plans:vec![],why:"off",edges:vec![],stops:vec![],steps:vec![],prefixes:vec![],points:vec![],point:Value::Null};
        if o.mode==0||o.mode>=5&&!matches!(o.mode,10|16|18|23|26){return res}
        let t=Instant::now();
        let model=match BoardModel::new(v,o.mode>=3,o.mode>=4){Ok(x)=>x,Err(reason)=>{res.why=reason;res.m.setup_ns=por::ns(t);return res}};
        let old=d.environment().por_identity();res.source=Some(old);
        let plans=if v.combat.unwrap().enemies.len()>1{model.joint(o,&mut res.m,v)}else{model.programs(o,&mut res.m)};
        for row in plans{
            let mut keys=row.node.route();
            for (i,x) in keys.iter_mut().enumerate(){*x|=(((row.targets>>(2*i))&3) as u8)<<4;}
            if !row.kill&&!row.barrier{keys.push(END)}
            if let Some(&i)=ranked.iter().find(|&&j|index(v,j,&old,&old)==keys[0]){
                res.plans.push(Route{row,keys,path:vec![i],live:true});
            }else{res.m.rejected+=1}
        }
        res.why=if res.plans.is_empty(){"unbound"}else{"used"};
        res.m.setup_ns=por::ns(t);res
    }
    pub(super) fn route(&mut self,v:View,d:&Driver,path:&[usize],reference:bool,order:&mut Vec<usize>)->Option<usize>{
        let old=self.source?;
        if !self.plans.iter().any(|r|r.live&&r.path==path){return None}
        let t=Instant::now();let current=d.environment().por_identity();
        let map=order.iter().map(|&a|(a,index(v,a,&old,&current))).collect::<Vec<_>>();
        let mut priority=None;let mut other=None;
        for r in &mut self.plans{
            if !r.live||r.path!=path{continue}
            if r.keys.len()<=path.len(){r.live=false;continue}
            let want=r.keys[path.len()];
            if let Some(&(a,_))=map.iter().find(|&&(_,i)|i==want){
                r.path.push(a);self.m.tracked+=1;
                if priority.is_none(){priority=Some(a)}
                else if other.is_none()&&priority!=Some(a){other=Some(a)}
            }else{r.live=false;self.m.rejected+=1}
        }
        if self.o.mode!=1 {
            if let Some(i)=priority{
                if !reference && Some(&i)!=order.first(){
                    let j=order.iter().position(|&x|x==i).unwrap();
                    order[..=j].rotate_right(1);self.m.changed+=1;
                }
                if Some(&i)==order.first(){priority=other}
                if priority.is_some(){self.m.scheduled+=1}
            }
        }else{priority=None}
        self.m.route_ns+=por::ns(t);
        priority
    }
    // Cheap observation of exact pre-EndTurn boards. Only assigned to a real, retained
    // outcome on that very edge. Separate timing runs may disable this and use light meters.
    pub(super) fn mark(&mut self,a:&[usize],v:View,i:usize){
        if (self.o.tie||self.o.measure) && matches!(v.menu[i],DrinkPotion{..}|DiscardPotion{..}){self.prefixes.push(a.to_vec())}
        if !self.o.measure{return}
        self.point=Value::Null;
        if matches!(v.menu[i],EndTurn) {
            let b=v.combat.unwrap();
            let dmg=b.enemies.iter().map(|e|e.hp.max(0)).sum::<i32>();
            let enemy=b.enemies.iter().map(|e|(&e.kind,&e.intent,&e.attack,&e.powers,e.block,e.hp>0)).collect::<Vec<_>>();
            // Exact observable mechanism and resource stratum for a *diagnostic* frontier;
            // card zones and numerical distance to phase thresholds are NOT assumed equivalent.
            use std::hash::{Hash,Hasher};
            let mut h=std::collections::hash_map::DefaultHasher::new();
            json!([b.hp,&b.relics,&b.powers,&b.potions,enemy]).to_string().hash(&mut h);
            self.point=json!([b.hp,b.block,dmg,h.finish()]);
        }
    }
    pub(super) fn accept(&mut self,v:&[usize],terminal:bool,t:usize){
        let paid=if (self.o.tie||self.o.measure)&&terminal{self.prefixes.iter().filter(|s|v.starts_with(s)).count()}else{0};
        self.steps.push((t,paid,if self.o.measure{ticks().1}else{0}));
        if self.o.measure{self.points.push(self.point.take())}
    }
    pub(super) fn record(&mut self,a:&[usize],v:View,i:usize,_d:&Driver,step:usize){
        let b=v.combat.unwrap();
        if self.o.detail{
            let key=index(v,i,&self.source.unwrap_or_else(||_d.environment().por_identity()),&_d.environment().por_identity());
            self.edges.push(json!([step,a,key,b.hp,b.energy,b.block,stacks(&b.powers,"Strength"),stacks(&b.powers,"Dexterity"),
                b.enemies.iter().map(|e|[e.hp,e.block,stacks(&e.powers,"Vulnerable"),stacks(&e.powers,"Weak")]).collect::<Vec<_>>(),
                relic(b,"PenNib"),b.potions,b.hand.iter().map(|x|(&x.kind,x.cost)).collect::<Vec<_>>(),format!("{:?}",v.menu[i]),({
                    let now=_d.environment().por_identity();let was=self.source.unwrap_or(now);
                    now.1.iter().take(b.enemies.len()).map(|x|was.1.iter().position(|y|x==y&&y.is_some())).collect::<Vec<_>>()
                }),(0..v.menu.len()).filter(|&j|Some(j)!=v.masked).collect::<Vec<_>>() ]));
        }
    }
    pub(super) fn stop(&mut self,a:&[usize],why:&str,t:usize){
        if self.o.detail{self.stops.push(json!([t,a,why]));}
        if self.o.mode==0{return}
        for r in &mut self.plans{
            if r.live && r.path==a{
                self.m.stops+=1;
                if r.keys.len()!=a.len(){r.live=false;self.m.rejected+=1}
            }
        }
    }
    pub(super) fn finish(self,choices:&[Value])->Value{
        let mut pure=vec![];let mut proposals=vec![];
        for r in self.plans{
            let mut found=None;
            if r.live && r.keys.len()==r.path.len(){
                found=choices.iter().position(|z|{
                    let a=z["actions"].as_array().unwrap();
                    a.len()==r.path.len() && a.iter().zip(&r.path).all(|(q,i)|q.as_u64()==Some(*i as u64))
                });
            }
            if let Some(i)=found{pure.push(i)}
            if self.o.detail{
                proposals.push(json!([r.keys,r.path,r.row.node.r,r.row.score,r.row.kill,r.row.barrier,found,r.row.lines]));
            }
        }
        let mut m=self.m;m.matched=pure.len();
        json!({"counter":m,"scope":self.why,"pure":pure,"paths":proposals,"edges":self.edges,"stops":self.stops,"metrics":self.steps,"points":self.points})
    }
}

pub(super) fn conserve(options:&[Value],z:&Value,i:usize)->usize{
    let end=&options[i]["end"];
    if end["terminal"]!=true||end["hp"].as_i64().unwrap_or(0)<=0{return i}
    let cost=|k:usize|z["nplan"]["metrics"][k][1].as_u64().unwrap();
    if cost(i)==0{return i}
    // Accepted, deterministic, SAME terminal HP only. Never switch from a live C edge.
    options.iter().enumerate().find(|(k,x)|x["end"]==*end && cost(*k)==0).map_or(i,|(j,_)|j)
}

// Only the untouched donor may advance the cache. Never store any tested arm past entry.
// One record per physical worker; the real current arm always branches by deep clone.
std::thread_local! {
    static DONOR:std::cell::RefCell<Option<(u32,Vec<Value>,Driver)>>=std::cell::RefCell::new(None);
}
pub(super) fn ancestor(seed:u32,prefix:&[Value])->Option<(Driver,usize)>{
    DONOR.with_borrow(|cache|{
        let (s,path,f)=cache.as_ref()?;
        if *s==seed && prefix.starts_with(path){Some((f.clone(),path.len()))}else{None}
    })
}
pub(super) fn deposit(seed:u32,prefix:&[Value],d:&Driver){
    DONOR.with_borrow_mut(|slot|*slot=Some((seed,prefix.to_vec(),d.clone())));
}

// Separate diagnostic lane, only read AFTER final choice under ncut. No archive, no score,
// no alternative from a previous arm is passed back to the proposer. This is STRICTER
// than equality of public boundary encodings. Terminal states have no such witness.
std::thread_local! {
    static LENS:std::cell::RefCell<(u64,Vec<sts2_core::CombatState>,Vec<Option<usize>>)>=std::cell::RefCell::new((0,vec![],vec![]));
}
pub(super) fn compare(run:u64,states:Vec<Option<sts2_core::CombatState>>){
    assert_ne!(run,0);
    LENS.with_borrow_mut(|(key,pool,labels)|{
        if *key!=run{*key=run;pool.clear();}
        labels.clear();
        for item in states{
            let ix=item.map(|s|{
                if let Some(k)=pool.iter().position(|x|*x==s){k}
                else{pool.push(s);pool.len()-1}
            });
            labels.push(ix)
        }
    })
}
pub(super) fn tags(run:u64)->Vec<Option<usize>>{
    LENS.with_borrow_mut(|(key,_,labels)|{
        assert_eq!(*key,run);std::mem::take(labels)
    })
}
