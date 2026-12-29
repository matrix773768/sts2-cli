//! Cheap public continuation. Reuse only card-subset combinatorics, never a quote or an action.
//! Pull legally actionable slots on each board. No action or observation crosses a rival path.
use super::*;
use tactics8::*;
use std::collections::HashMap;
#[derive(Eq,PartialEq,Hash,Copy,Clone,Default)]
struct Piece{cost:u8,base:i16,guard:i16,util:i16,flags:u8}
#[derive(Hash,Eq,PartialEq,Default,Copy,Clone)]
struct Key{cards:[Piece;10],count:usize,energy:u8}
#[derive(Default,Copy,Clone)]
struct Set{mask:u16,atk:i32,base:i32,guard:i32,hits:i32,def:i32,boost:i32,util:i32,cost:u8}
impl Key{
    fn compile(&self)->Vec<Set>{
        let mut items=Vec::with_capacity(1<<self.count.min(7));
        items.push(Set::default());
        for i in 0..self.count{
            let c=self.cards[i];
            for j in 0..items.len(){
                let v=items[j];if c.cost>self.energy-v.cost{continue}
                items.push(Set{mask:v.mask|(1<<i),atk:v.atk+((c.flags&1)!=0)as i32,
                    base:v.base+c.base as i32,guard:v.guard+c.guard as i32,
                    def:v.def+(c.guard>0)as i32,hits:v.hits+(c.flags>>2)as i32,
                    boost:v.boost+((c.flags&2)!=0)as i32,util:v.util+c.util as i32,cost:v.cost+c.cost});
            }
        }
        items
    }
}
#[derive(Default)]
pub struct Bank{
    all:HashMap<Key,(usize,Vec<Set>)>,
    pub hits:usize,pub rival:usize,pub attempts:usize,pub combinations:usize,pub avoided:usize,pub lookup:u64,pub formation:u64
}
impl Bank{
    pub fn pick(&mut self,f:&Frame,route:usize,sharing:bool)->Res<usize>{
        use Action::*;
        let v=f.view();let b=v.combat.unwrap();let gap=incoming(b);
        if b.choice.is_some()||b.hand.len()>10||b.energy<=0{return order(f,0,1).first().copied().ok_or("no-mu".into())}
        let mut k=Key{energy:b.energy.min(20)as u8,..Key::default()};
        let mut bit=[0u16;10];
        let mut actions=Vec::with_capacity(v.menu.len());
        for (i,&a)in v.menu.iter().enumerate(){
            if Some(i)==v.masked{continue}
            let PlayCard{hand_idx:h,..}=a else{continue};
            actions.push((i,h,rank(b,a,0)));
            if bit[h]!=0{continue}
            let c=&b.hand[h];let name=c.kind.as_str();
            let attack=c.card_type=="Attack";
            let multi=match name{"TwinStrike"|"RipAndTear"|"DaggerSpray"=>2,"SwordBoomerang"|"Pummel"=>3,_=>1};
            let bon=matches!(name,"Bash"|"Shockwave"|"Uppercut"|"Thunderclap"|"Tremble");
            let help=if booster(name){14}else if c.card_type=="Power"{10}else if reveal(name){6}else if bon{5}else if matches!(name,"Disarm"|"Armaments"|"Intimidate"|"Impervious"|"ShrugItOff"){9}else if c.cost<=0{2}else if !attack&&c.block<=0{3}else{0};
            let p=Piece{cost:c.cost.clamp(0,20)as u8,base:(c.damage.max(0)*multi).min(500)as i16,
                guard:c.block.clamp(0,500)as i16,util:help,flags:attack as u8+2*bon as u8+if attack{multi as u8*4}else{0}};
            bit[h]=1<<k.count;k.cards[k.count]=p;k.count+=1;
        }
        if actions.len()<2{return order(f,0,1).first().copied().ok_or("no-mu-action".into())}
        self.attempts+=1;
        let start=Instant::now();
        let local;
        let table=if sharing{
            use std::collections::hash_map::Entry;
            match self.all.entry(k){
                Entry::Occupied(a)=>{
                    let (owner,items)=a.into_mut();self.hits+=1;
                    self.rival+=(*owner!=route)as usize;self.avoided+=items.len();
                    self.lookup+=start.elapsed().as_nanos()as u64;
                    items.as_slice()
                }
                Entry::Vacant(a)=>{
                    self.lookup+=start.elapsed().as_nanos()as u64;
                    let clock=Instant::now();
                    let seq=k.compile();self.formation+=clock.elapsed().as_nanos()as u64;self.combinations+=seq.len();
                    let clock=Instant::now();let t=a.insert((route,seq));self.lookup+=clock.elapsed().as_nanos()as u64;
                    t.1.as_slice()
                }
            }
        }else{
            local=k.compile();self.formation+=start.elapsed().as_nanos()as u64;self.combinations+=local.len();
            local.as_slice()
        };
        // Heuristic ordering: no assumption that all subsets or targets are feasible in sequence.
        // Only the first legal binding is returned. New observations cause a fresh computation.
        let strength=power(&b.powers,"Strength");let dex=power(&b.powers,"Dexterity");
        let weak=power(&b.powers,"Weak")>0;let frail=power(&b.powers,"Frail")>0;
        let focus=b.enemies.iter().filter(|e|e.hp>0).min_by_key(|e|e.hp+e.block);
        let left=focus.map_or(1000,|e|e.hp+e.block);
        let mut best=(-10000,0);
        for u in table.iter().skip(1){
            let dmg=(u.base+strength*u.hits).max(0);
            let dmg=if weak{dmg*3/4}else{dmg};
            let dmg=if focus.is_some_and(|q|vulnerable(q)>0){dmg*3/2}else if u.boost>0&&u.atk>1{dmg*5/4}else{dmg};
            let guard=(u.guard+u.def*dex).max(0);
            let def=if frail{guard*3/4}else{guard};
            let kill=dmg>=left;
            let full=kill&&alive(b)==1;
            let blocked=if full{gap}else{gap.min(def+if kill{focus.map_or(0,attack)}else{0})};
            let merit=dmg*3+blocked*9+u.util*3+if full{700}else if kill{74}else{0};
            if merit>best.0{best=(merit,u.mask)}
        }
        actions.iter().filter(|(_,h,_)|bit[*h]&best.1!=0).max_by_key(|&&(i,_,r)|(r,std::cmp::Reverse(i))).map(|a|a.0)
            .or_else(||order(f,0,1).first().copied()).ok_or("no-recipe".into())
    }
}
