// 4 disjoint banks: raw, identity, shared effect, identity with effect.
// Entity conjunctions are made before pooling. No rule or planner is called here.
use crate::definitions5::rules;
pub const VERSION:u32=0x050302;
pub const D:usize=65536;
#[inline] pub fn name(s:&str)->u32{
    s.as_bytes().iter().fold(2166136261u32,|h,&k|(h^k as u32).wrapping_mul(16777619))
}
#[inline] pub fn pair(a:u32,b:u32)->u32{
    let mut v=a.wrapping_mul(0x9e3779b9)^b.wrapping_mul(0x7feb352d);
    v=(v^(v>>16)).wrapping_mul(0x85ebca6b);v^(v>>13)
}
#[derive(Default,Clone)]
pub struct Facts{
    pub rows:Vec<(u32,f32)>, pub flags:u64, pub holes:u32,pub defs:u32
}
impl Facts{
    pub fn new()->Self{Self{rows:Vec::with_capacity(232),..Default::default()}}
    #[inline] pub fn value(&mut self,k:u32,v:f32){
        if v!=0. {self.rows.push((k,v))}
    }
    #[inline] pub fn term(&mut self,tier:u32,a:u32,b:u32,v:f32){
        if v==0.{return}
        let mixed=pair(a,b);
        let h=if tier==0{512+(mixed%15872)}else{tier*16384+(mixed&16383)};
        // Retain the high signature bits in the audit stream. The input uses low 16.
        self.value(h|(mixed&0xffff0000),v)
    }
    #[inline] pub fn scalar(&mut self,i:u32,v:i32,scale:f32){self.value(i,v as f32/scale)}
    pub fn hero(&mut self,finite:bool,hp:i32,max:i32,energy:i32,block:i32,turn:i32){
        self.value(if finite{1}else{2},1.);
        self.scalar(3,hp,50.);self.scalar(4,max,80.);
        self.scalar(5,energy,3.);self.scalar(6,block,12.);self.scalar(7,turn,5.);
        self.term(0,1,energy as u32,1.);
        if finite{self.term(0,2,(hp.max(0)/10)as u32,1.)}
    }
    pub fn pending(&mut self,kind:&str,due:i32,source:&str,target:i32){
        let k=name(kind);
        self.term(0,3,k,1.);
        if due<0{self.value(8,1.)}else{self.scalar(9,due,3.);self.term(0,4,due as u32,1.)}
        if !source.is_empty(){self.term(1,k,name(source),1.);self.term(3,pair(k,name(source)),(target+1)as u32,1.)}
        self.term(2,k,(target+1)as u32,1.);
        if kind=="draw"{self.flags|=1}
        if kind=="choice"{self.flags|=2}
    }
    pub fn enemy(&mut self,j:u32,id:u32,hp:i32,cap:i32,shield:i32,dmg:i32,hits:i32,ph:u32){
        let slot=if j<12{48+8*j}else{self.holes+=1;144};
        self.term(1,150+j,id,1.);
        self.term(0,160+j,ph,1.);
        let special=hp>=1_000_000 || cap>=1_000_000;
        if special{
            // V0.113 SENTINEL_HP_MIN, after interrupted death. Encoded separately,
            // not a target value and not a terminal. Keep exact observed pair.
            self.term(0,9300+j,pair(hp as u32,cap as u32),1.);
            self.value(245+j.min(11),1.);
        }
        let (hp,cap)=if special{(0,0)}else{(hp,cap)};
        if hp<=0 && !special{self.value(slot+7,1.);self.flags|=4;return}
        self.value(slot,1.);
        for (i,(v,k)) in [(hp,40.),(cap,70.),(shield,10.),(dmg,12.),(hits,2.)].iter().enumerate(){
            self.scalar(slot+1+i as u32,*v,*k);self.scalar(18+i as u32,*v,*k);
        }
        self.value(17,1.);
        self.term(1,200+id%4096,ph,1.);
        self.term(1,300+j,id,hp as f32/40.);
        self.term(2,400+j,ph,hp as f32/40.);
        self.term(2,500+j,hits as u32,dmg as f32/12.);
        self.term(2,600+j,hits as u32,1.);
        self.term(2,700+j,ph,dmg as f32/12.);
        self.term(3,800+id%4096,ph,hp as f32/40.);
        if hits>1{self.flags|=8}
    }
    // zone: hand=0, bag=1, discard=2, exhaust=3, in play=4, top=5,
    // bottom=6, choice=7, potion=8, relic=9, player=10, enemies>=11.
    pub fn mechanism(&mut self,zone:u32,n:&str,up:i32,count:f32,power:i32,source:u32){
        let ds=rules(n);
        if ds.is_empty(){self.holes+=1;self.term(2,10,zone,count*0.25);return}
        self.defs+=1;
        for (idx,&(fire,op,to,base,extra,time))in ds.iter().enumerate(){
            let key=name(op);let a=pair(name(fire),key);let b=pair(name(to),idx as u32);
            let param=if base==0{power}else{base+up*extra};
            self.term(2,1000+zone,key,count);
            self.term(2,1100+zone,a,count);
            self.term(2,1200+zone,pair(a,b),count*param as f32/5.);
            self.term(2,1300+zone,pair(a,source),count);
            if time>0{self.term(2,1400+zone,pair(a,time as u32),count)}
            if zone>=10{self.term(2,1500+zone,a,count*power as f32/4.)}
        }
    }
    pub fn power(&mut self,zone:u32,n:&str,amount:i32,owner:u32){
        let k=name(n);
        self.term(1,1600+zone,k,1.);
        self.term(1,1700+zone,k,amount as f32/4.);
        self.term(1,1800+zone,pair(k,amount as u32),1.);
        self.term(3,owner,k,amount as f32/4.);
        if zone==10{
            let j=match n{"Strength"=>10,"Dexterity"=>11,"Weak"=>12,"Vulnerable"=>13,"NoDraw"=>14,"Frail"=>15,"Thorns"=>16,_=>0};
            if j!=0{self.scalar(j,amount,3.)}
            self.flags|=match n{"Strength"=>1<<4,"Rage"=>1<<5,"DemonForm"=>1<<6,"FeelNoPain"=>1<<7,
                "SetupStrike"|"FlexPotion"=>1<<8,"TheBomb"=>1<<9,"Thorns"=>1<<10,"Rupture"=>1<<11,_=>0};
        }else if zone>=11{
            let j=match n{"Vulnerable"=>1,"Weak"=>2,"Strength"=>3,"Artifact"=>4,_=>0};
            if j>0{self.scalar(156+(zone-11).min(11)*5+j,amount,3.)}
            self.flags|=match n{"Vulnerable"=>1<<12,"Weak"=>1<<13,"Minion"=>1<<14,"Artifact"=>1<<15,"Strength"=>1<<16,_=>0};
        }
        self.mechanism(zone,n,0,1.,amount,owner)
    }
    pub fn bomb(&mut self,turns:i32,amount:i32){
        self.power(10,"TheBomb",turns,0);
        self.term(2,1900,turns as u32,amount as f32/40.);
        self.term(2,1901,pair(turns as u32,amount as u32),1.);
    }
    #[allow(clippy::too_many_arguments)]
    pub fn card(&mut self,zone:u32,pos:u32,n:&str,count:i32,up:i32,cost:i32,base:i32,hit:i32,block:i32,tgt:u32,variant:u32){
        let id=name(n);let z=zone;let c=count as f32;
        let state=pair(up as u32,pair(cost as u32,variant));
        self.value(24+zone,c*0.25);
        self.term(1,2000+z,id,c);
        self.term(1,2100+z,pair(id,state),c);
        self.term(0,2200+z,cost as u32,c*0.25);
        if up!=0{self.term(0,2300+z,up as u32,c)}
        if pos>0{self.term(1,2400+z,pair(id,pair(state,pos)),c)}
        if variant!=0{self.term(1,2500+z,pair(id,variant),c)}
        if cost!=base{self.term(0,2600+z,pair(cost as u32,base as u32),c)}
        let attrs=pair(tgt,pair(cost as u32,up as u32));
        if hit!=0{
            self.term(2,2700+z,attrs,c*hit as f32/10.);
            self.term(2,2800+z,tgt,c*hit as f32/10.);
        }
        if block!=0{self.term(2,2900+z,attrs,c*block as f32/8.);self.term(2,3000+z,0,c*block as f32/8.)}
        self.term(2,3100+z,tgt,c*0.25);
        if pos>0 {self.term(2,3200+z,pair(attrs,pos),c)}
        if zone==5{self.flags|=1<<17}
        if zone<3||zone==5{
            self.flags|=match n{"TwinStrike"|"DaggerSpray"|"Whirlwind"|"SwordBoomerang"=>1<<18,
            "FiendFire"|"BurningPact"|"TrueGrit"|"SecondWind"=>1<<19,"Offering"|"Bloodletting"|"Hemokinesis"=>1<<20,
            "TheBombCard"=>1<<21,"Headbutt"=>1<<22,"BattleTrance"=>1<<23,"Inflame"=>1<<24,
            "Anger"=>1<<25,"PommelStrike"=>1<<26,"RageCard"=>1<<27,"DemonFormCard"=>1<<28,"BodySlam"=>1<<29,_=>0};
        }
        self.mechanism(z,n,up,c,0,attrs)
    }
    pub fn thing(&mut self,z:u32,n:&str,qty:Option<i32>,pos:u32){
        let k=name(n);
        self.term(1,3300+z,k,1.);
        self.term(1,3400+z,pair(pos,k),1.);
        if let Some(x)=qty{self.term(1,3500+z,k,x as f32/4.)}else{self.term(0,3600+z,0,0.25)}
        if z==8{self.value(35,1.);self.flags|=1<<30}
        if matches!(n,"FairyInABottle"|"LizardTail"){self.flags|=1<<31}
        self.mechanism(z,n,0,1.,qty.unwrap_or(0),0)
    }
    pub fn write(&self,out:&mut impl std::io::Write){
        let mut bytes=Vec::with_capacity(self.rows.len()*8+16);
        for c in [self.rows.len()as u32,self.flags as u32,self.holes,self.defs] {bytes.extend_from_slice(&c.to_le_bytes())}
        for &(k,v)in &self.rows{bytes.extend_from_slice(&k.to_le_bytes());bytes.extend_from_slice(&v.to_le_bytes())}
        out.write_all(&bytes).unwrap();
    }
}
