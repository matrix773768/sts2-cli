// Target identity comes only from the visible slot, kind and maximum health.
// A hand supplies a Pareto set over one target, the rest and shared guard.
#[derive(Clone)]
pub(crate) struct Projection{
    id:Vec<(String,i32)>,
    alive:Vec<bool>,
    due:Vec<i32>,
    alive_count:i32,
    options:Vec<Vec<(i32,i32,i32)>>,
}
fn roster(b:&Board)->Vec<(String,i32)>{
    b.enemies.iter().map(|e|(e.kind.clone(),e.max_hp)).collect()
}
impl Projection{
    pub(crate) fn record(&self)->serde_json::Value{
        serde_json::json!([self.alive,self.due,self.options])
    }
}
pub(crate) fn forecast(v:View)->Option<Projection>{
    let b=v.combat?;
    if b.enemies.len()<2||b.enemies.len()>6||b.choice.is_some()||b.hand.is_empty(){return None}
    let n=b.enemies.len();
    let alive=b.enemies.iter().map(|e|e.hp>0).collect::<Vec<_>>();
    let alive_count=alive.iter().filter(|e|**e).count()as i32;
    if alive_count==0{return None}
    let due=b.enemies.iter().map(|e|if e.hp>0{e.attack.map_or(0,|(d,h)|d.max(0)*h as i32)}else{0}).collect::<Vec<_>>();
    let gap=(threat(b)-b.block).max(0);
    let mut cards=vec![Vec::new();b.hand.len()];
    for (i,p) in v.menu.iter().enumerate(){
        if Some(i)==v.masked{continue}
        let PlayCard{hand_idx,target}=*p else{continue};
        let card=&b.hand[hand_idx];
        if !(0..=b.energy).contains(&card.cost){continue}
        let mut x=Item::default();
        estimate(b,card,&mut x,target,gap);
        // Group damage is an approximation for other targets. Never allocate
        // damage to the focal unit unless that actual option hits it.
        cards[hand_idx].push(x);
    }
    let mut options=vec![vec![];n];
    for i in 0..n{
        if !alive[i]{continue}
        let mut combos=vec![(0i32,0i32,0i32,0i32)];
        for slot in &cards{
            let len=combos.len();
            for x in slot{
                let left=x.hit[i].max(0).min(500);
                let right=x.hit.iter().zip(&b.enemies).enumerate().filter(|(k,(_,e))|*k!=i&&e.hp>0)
                    .map(|(_,(&h,e))|(h-e.block).max(0).min(e.hp)).sum::<i32>().min(800);
                let guard=(x.weak+x.guard).clamp(0,300);
                for j in 0..len{
                    let (used,l,r,d)=combos[j];
                    let v=(used+x.cost,l+left,r+right,d+guard);
                    if v.0>b.energy{continue}
                    if !combos.iter().any(|&(a,b,c,d)|a<=v.0&&b>=v.1&&c>=v.2&&d>=v.3){combos.push(v)}
                }
            }
            if combos.len()>600{return None}
        }
        let fr=&mut options[i];
        for (_,a,c,d)in combos{
            let a=(a-b.enemies[i].block).max(0);
            let d=d+b.block;
            if fr.iter().any(|&(x,y,z)|x>=a&&y>=c&&z>=d){continue}
            fr.retain(|&(x,y,z)|x>a||y>c||z>d);
            fr.push((a,c,d))
        }
        fr.sort_unstable()
    }
    Some(Projection{id:roster(b),alive,due,alive_count,options})
}
const SIDE_G:usize=35;
const COUNT_G:usize=SIDE_G*SIDE_G;
struct Plane{
    step:[i32;2],
    surfaces:Vec<Option<Vec<i32>>>,
}
impl Plane{
    fn new(x:i32,y:i32)->Self{
        let w=|n:i32|((n+33)/34).max(1);
        Self{step:[w(x),w(y)],surfaces:vec![]}
    }
    fn price(&self,t:usize,hp:i32,rest:i32)->Option<i32>{
        let v=self.surfaces.get(t)?.as_ref()?;
        let [a,b]=self.step;
        let x=hp/a;let y=rest/b;
        if x>=34||y>=34 || x<0 ||y<0{return None}
        let k=x as usize*SIDE_G+y as usize;
        let u=hp%a;let w=rest%b;
        Some(((v[k]*(a-u)+v[k+SIDE_G]*u)*(b-w)+(v[k+1]*(a-u)+v[k+SIDE_G+1]*u)*w)/(a*b))
    }
}
pub(crate) struct Series {
    id:Vec<(String,i32)>, tables:Vec<Plane>,start:u32,
    pub(crate) usage:[usize;4],
}
impl Series{
    pub(crate) fn build(b:&Board,data:&[Vec<Projection>],blur:bool)->Option<Self>{
        let n=b.enemies.len();
        if n<2||n>6||b.enemies.iter().filter(|e|e.hp>0).count()<2{return None}
        let id=roster(b);
        let mut tables=vec![];
        let total=b.enemies.iter().map(|e|e.hp.max(0)).sum::<i32>();
        for (j,target) in b.enemies.iter().enumerate(){
            let mut plane=Plane::new(target.hp+12,total-target.hp+18);
            let [a,c]=plane.step;
            let mut after=vec![0.;COUNT_G];
            for (k,u)in after.iter_mut().enumerate(){*u=(a*(k/35)as i32+c*(k%35)as i32)as f64*6.}
            for lag in data.iter().rev(){
                let mut out=vec![0.;COUNT_G];
                let mut count=0;
                for p in lag.iter().filter(|p|p.id==id && p.alive[j]){
                    count+=1;
                    let mut hand=vec![1e9f64;COUNT_G];
                    let tot=p.due.iter().sum::<i32>()as f64;
                    let left=if blur{tot/p.alive_count as f64}else{p.due[j]as f64};
                    for &(x,y,d) in &p.options[j]{
                        let dx=((x+a/2)/a).min(34)as usize;
                        let dy=((y+c/2)/c).min(34)as usize;
                        let pay=[0.,(tot-left-d as f64).max(0.)*12.,(left-d as f64).max(0.)*12.,(tot-d as f64).max(0.)*12.];
                        for i in 0..SIDE_G{
                            let base=i.saturating_sub(dx)*SIDE_G;
                            let values=&mut hand[i*SIDE_G..(i+1)*SIDE_G];
                            let off=if i>dx{2}else{0};
                            let one=after[base]+pay[off];
                            for r in &mut values[..=dy]{*r=r.min(one)}
                            for (r,h)in values[dy+1..].iter_mut().zip(&after[base+1..base+SIDE_G-dy]){
                                *r=r.min(*h+pay[off+1])
                            }
                        }
                    }
                    for (x,y)in out.iter_mut().zip(hand){*x+=y}
                }
                if count>=2 {
                    for x in &mut out{*x/=count as f64}
                    after=out;
                    plane.surfaces.push(Some(after.iter().map(|x|x.round()as i32).collect()));
                }else{plane.surfaces.push(None)}
            }
            plane.surfaces.reverse();
            tables.push(plane)
        }
        Some(Self{id,tables,start:b.turn,usage:[0;4]})
    }
    fn marginal(&mut self,b:&Board,a:Total)->Option<i32>{
        if b.enemies.len()!=self.id.len() || self.id.iter().zip(&b.enemies).any(|((k,h),e)|*h!=e.max_hp||*k!=e.kind){return None}
        let t=b.turn.saturating_sub(self.start)as usize;
        let mut before=[0;6];let mut after=[0;6];
        for (k,e)in b.enemies.iter().enumerate(){
            before[k]=e.hp.max(0);
            let d=a.hit[k]+if a.late!=0{a.guard}else{0};
            after[k]=(before[k]-(d-e.block).max(0)).max(0)
        }
        let orig:i32=before.iter().sum();
        let new:i32=after.iter().sum();
        if before.iter().filter(|x|**x>0).count()<2{return None}
        let mut sum=0;let mut n=0;
        for (k,plane)in self.tables.iter().enumerate(){
            if before[k]==0{continue}
            if let (Some(x),Some(y))=(plane.price(t,before[k],orig-before[k]),plane.price(t,after[k],new-after[k])){
                sum+=x-y;n+=1
            }
        }
        if n==0{return None}
        self.usage[1]+=1;
        self.usage[2]+=n;
        Some(sum/n as i32)
    }
}
thread_local!{
    static MULTI:std::cell::RefCell<Option<Series>>=const{std::cell::RefCell::new(None)};
}
pub(crate) fn attach(s:Option<Series>)->Option<Series>{MULTI.with(|k|k.replace(s))}
fn focus_trade(b:&Board,a:Total,dmg:i32,price:i32)->i32{
    let fixed=dmg*price;
    let pooled=trade(b,dmg,fixed);
    if dmg<=0{return pooled}
    MULTI.with(|k|{
        let mut slot=k.borrow_mut();
        let Some(book)=slot.as_mut()else{return pooled};
        book.usage[0]+=1;
        let Some(d)=book.marginal(b,a)else{return pooled};
        let w=FORECAST.with(|v|v.borrow().as_ref().unwrap().scale);
        let value=fixed+(d.clamp(0,(dmg*18).max(16))-fixed)*w/100;
        if value!=pooled{book.usage[3]+=1}
        value
    })
}
