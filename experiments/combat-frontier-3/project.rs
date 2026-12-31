//! Cheap planning beyond the exact legal prefix. No calls to an actor.
//! A menu is a set of jointly payable bundles. Damage beyond the marked
//! target is lost; lethal cancels its pressure. At the next hand reallocate.
use super::*;
fn power(p:&[(String,i32)],k:&str)->i32{
    p.iter().find(|(n,_)|n==k).map_or(0,|v|v.1)
}
#[derive(Clone,Copy,Default,Eq,PartialEq,Debug,Hash)]
pub struct Unit{fee:i32,hit:i32,guard:i32,swings:i32,all:bool,setup:i32,vuln:i32}
fn unit(c:&CardFact,ready:bool)->Unit{
    let k=c.kind.as_str();
    let fee=if ready{c.cost}else{c.base_cost as i32};
    let n=match k{"TwinStrike"=>2,"SwordBoomerang"=>3+(c.level>0)as i32,_=>1};
    let aoe=c.target.contains("AllEnemies");
    Unit{fee:if fee<0{2}else{fee},hit:c.damage.max(0)*n,guard:c.block.max(0),
        swings:if c.damage>0{n}else{0},all:aoe,
        setup:match k{"Inflame"=>2+i32::from(c.level>0),"DemonForm"=>4,_=>0},
        vuln:match k{"Bash"=>2+i32::from(c.level>0),"Thunderclap"=>1,_=>0}}
}
#[derive(Clone,Default)]
pub struct Stock{top:Vec<Unit>,bag:Vec<Unit>,bottom:Vec<Unit>,discard:Vec<Unit>,pub str_:i32}
impl Stock{
    pub fn new(b:&Board)->Self{
        let mut bag=vec![];
        for (c,n) in &b.bag{bag.extend(std::iter::repeat_n(unit(c,false),*n));}
        Self{top:b.top.iter().map(|c|unit(c,false)).collect(),bag,
             bottom:b.bottom.iter().map(|c|unit(c,false)).collect(),
             discard:b.discard.iter().chain(&b.hand).chain(&b.play).filter(|c|c.kind!="AscendersBane").map(|c|unit(c,false)).collect(),
             str_:power(&b.powers,"Strength")}
    }
    fn hand(&self,col:u64)->Vec<Unit>{
        let mut v=self.top.clone();
        let mut key=mix(col^0x563bc8);
        for zone in [&self.bag,&self.bottom,&self.discard]{
            if v.len()>=5{break}
            let mut part=zone.clone();
            if !std::ptr::eq(zone,&self.bottom){
                for n in (1..part.len()).rev(){key=mix(key);part.swap(n,key as usize%(n+1));}
            }
            v.extend(part);
        }
        v.truncate(5);v
    }
}
#[derive(Clone,Copy,Default,Debug,Eq,PartialEq)]
struct Mix{single:i32,all:i32,guard:i32,power:i32,vuln:i32}
fn bundles(h:&[Unit],energy:i32,strength:i32,dex:i32,weak:bool,frail:bool)->Vec<Mix>{
    let mut v=vec![(energy,Mix::default())];
    for c in h{
        if c.hit+c.guard+c.setup+c.vuln==0{continue}
        for i in 0..v.len(){
            let (e,mut w)=v[i];if c.fee>e{continue}
            let mut x=(c.hit+c.swings*strength).max(0);
            if weak{x=x*3/4}
            if c.all{w.all+=x}else{w.single+=x}
            if c.guard>0{w.guard+=(c.guard+dex).max(0)*if frail{3}else{4}/4;}
            w.power+=c.setup; w.vuln+=c.vuln;
            v.push((e-c.fee,w));
        }
    }
    let mut menu:Vec<Mix>=vec![];
    let better=|x:Mix,y:Mix|x.single>=y.single && x.all>=y.all && x.guard>=y.guard && x.power>=y.power && x.vuln>=y.vuln;
    for (_,x)in v{
        if menu.iter().any(|y|better(*y,x)){continue}
        menu.retain(|y|!better(x,*y));
        menu.push(x)
    }
    menu
}
#[derive(Clone,Copy,Default,Debug)]
pub struct Task{pub hp:i32,pub block:i32,pub due:i32,pub vuln:i32,pub pressure:f64}
pub fn tasks(b:&Board)->Vec<Task>{
    let count=b.enemies.iter().filter(|e|e.hp>0).count().max(1);
    b.enemies.iter().filter(|e|e.hp>0).map(|e|{
        let (a,n)=e.attack.unwrap_or_default();
        let due=(a*n as i32).max(0);
        let nominal=if count>1{(6.+e.max_hp as f64/36.).min(13.)}else{(10.+e.max_hp as f64/25.).min(25.)};
        let pressure=0.65*nominal+0.35*if due==0{nominal*1.25}else{due as f64};
        Task{hp:e.hp,block:e.block,due,vuln:power(&e.powers,"Vulnerable"),pressure}
    }).collect()
}
fn after(e:Task,w:Mix,focus:bool)->Task{
    let mut raw=w.all+if focus{w.single}else{0};
    if e.vuln>0{raw=raw*3/2}
    Task{hp:(e.hp-(raw-e.block).max(0)).max(0),block:0,
         due:if e.due==0{(e.pressure*1.28)as i32}else{(e.pressure*0.91)as i32},
         vuln:(e.vuln+if focus{w.vuln}else{0}-1).max(0),pressure:e.pressure}
}
fn tail(hp:f64,press:f64,power:i32)->f64{
    // Fluid relaxation after two hands: net HP exposed per unit output.
    if hp<=0.{return 0.}
    let pace=(17.+2.2*power as f64).max(7.);
    let effective=(press-4.8).max(3.8);
    effective*(hp/pace-0.25).max(0.)+hp.min(pace)*0.135
}
#[derive(Clone,Debug,Default)]
pub struct Forecast{pub value:f64,pub now:f64,pub later:Vec<f64>,pub samples:Vec<[i32;3]>,pub focuses:usize,pub front:usize}
pub fn forecast(b:&Board,anchor:&Board,cfg:&Config)->Forecast{
    let targets=tasks(b);let p=&b.powers;
    if targets.is_empty(){return Forecast{value:3.,..Default::default()}}
    let strength=power(p,"Strength");
    let dex=power(p,"Dexterity");
    let live=b.hand.iter().map(|c|unit(c,true)).collect::<Vec<_>>();
    let menu=bundles(&live,b.energy,strength,dex,power(p,"Weak")>0,power(p,"Frail")>0);
    let origin=if cfg.common{anchor}else{b};
    let stock=Stock::new(origin);
    let next=if cfg.common{stock.str_}else{strength};
    let mut law=Vec::new();let mut samples=Vec::new();
    for k in 0..cfg.cols{
        let h=stock.hand(cfg.salt^k as u64);
        samples.push([h.iter().map(|x|x.hit).sum(),h.iter().map(|x|x.guard).sum(),h.iter().map(|x|x.fee).sum()]);
        law.push(bundles(&h,b.max_energy.max(1),next,dex,power(p,"Weak")>1,power(p,"Frail")>1))
    }
    let mut result=Forecast{value:f64::INFINITY,samples,front:menu.len(),..Default::default()};
    let mut state=Vec::with_capacity(targets.len());let mut values=Vec::with_capacity(law.len());
    for w in &menu{
        for i in 0..targets.len(){
            if i>0&&w.single+w.vuln==0{break}
            state.clear();values.clear();
            let mut incoming=0;
            for (j,e) in targets.iter().enumerate(){
                let u=after(*e,*w,i==j);
                if u.hp>0{state.push(u);incoming+=e.due}
            }
            let cost=(incoming-b.block-w.guard).max(0);
            let now=cost as f64+if cost>=b.hp{30.}else{0.};
            for future in &law{
                let mut best=if state.is_empty(){0.}else{1e8};
                for m in future{
                    for focus in 0..state.len(){
                        if focus>0&&m.single==0{break}
                        let mut due=0;let mut hp=0;let mut pr=0.;
                        for (j,e)in state.iter().enumerate(){
                            let t=after(*e,*m,focus==j);
                            if t.hp>0{due+=e.due;hp+=t.hp;pr+=e.pressure;}
                        }
                        let fee=(due-m.guard).max(0);
                        let est=fee as f64+tail(hp as f64,pr,next+w.power+m.power);
                        if est<best{best=est}
                    }
                }
                values.push(best);
            }
            let v=now+values.iter().sum::<f64>()/law.len()as f64;
            if v<result.value{result.value=v;result.now=now;result.focuses=i;result.later.clone_from(&values)}
        }
    }
    result
}
