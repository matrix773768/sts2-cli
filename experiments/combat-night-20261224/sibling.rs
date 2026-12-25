
// Fixed-length public feature vector. The exact same function runs at enqueue (student)
// and dequeue (shadow teacher). No outcome, previous priority prediction or private key.
fn simple_pressure(b:&Board)->(i32,i32,i32,i32) {
    let mut threat=0;let mut life=0;let mut low=i32::MAX;let mut count=0;
    for e in &b.enemies{
        if e.hp<=0{continue}
        let rem=e.hp+e.block;
        life+=rem;low=low.min(rem);count+=1;
        threat+=e.attack.map_or(0,|(x,n)|x.max(0)*n as i32);
    }
    (life,low.min(2000),threat,count)
}
#[derive(Clone,Copy,Default)]
pub(super) struct Origin{
    e:i32,hand:i32,block:i32,hp:i32,s:i32,life:i32,threat:i32,foes:i32,pots:i32,legal:i32,
}
impl Origin{
    pub(super) fn start(v:View)->Self{
        let b=v.combat.unwrap();let (life,_,threat,foes)=simple_pressure(b);
        Self{e:b.energy,hand:b.hand.len()as i32,block:b.block,hp:b.hp,s:stacks(&b.powers,"Strength"),life,threat,foes,
             pots:b.potions.len()as i32,legal:(v.menu.len()-usize::from(v.masked.is_some())) as i32}
    }
    pub(super) fn vector(&self,node:&Frontier)->[i32;64]{
        let v=node.parent.1.view();let b=v.combat.unwrap();let a=v.menu[node.next];
        let (life,low,pressure,n)=simple_pressure(b);
        let strength=stacks(&b.powers,"Strength");let dex=stacks(&b.powers,"Dexterity");
        let hits=|j:usize|b.enemies[j].attack.map_or(0,|(x,n)|x.max(0)*n as i32);
        let mut kind=0i32;let mut cost=0;let mut block=0;let mut damage=0;let mut up=0;let mut mech=0;
        let mut attack=0;let mut power=0;let mut reveal=0;let mut vprep=0;
        let mut aim=None;
        match a{
            PlayCard{hand_idx,target}=>{
                kind=1;aim=target;
                let c=&b.hand[hand_idx];
                cost=c.cost;block=c.block;damage=c.damage;up=c.level as i32;
                attack=(c.card_type=="Attack")as i32;power=(c.card_type=="Power")as i32;
                mech=(c.affliction!="None"||c.replay!=0||!c.enchantments.is_empty()||c.keywords!="None")as i32;
                if let Some(skill)=card(c,0){
                    reveal=skill.reveal as i32;
                    damage*=skill.hits;
                }
                vprep=matches!(c.kind.as_str(),"Uppercut"|"Thunderclap"|"Bash"|"Clothesline"|"Tremble"|"MoltenFist")as i32;
            },
            DrinkPotion{target,..}=>{kind=2;aim=target},
            DiscardPotion{..}=>kind=3,
            EndTurn=>kind=4,
            CombatResolveChoice{..}=>kind=5,
            _=>{}
        }
        let mut enemy_life=0;let mut t=0;let mut vul=0;let mut weak=0;
        if let Some(j)=aim{
            if let Some(e)=b.enemies.get(j as usize){
                enemy_life=e.hp+e.block;t=hits(j as usize);
                vul=stacks(&e.powers,"Vulnerable");weak=stacks(&e.powers,"Weak")
            }
        }
        let gap=pressure-b.block;
        let span=v.menu.len()as i32-i32::from(v.masked.is_some());
        let [rank,dev]=node.local;
        [rank,(rank==1)as i32,dev,node.path.len()as i32,node.rank as i32,(node.rank==0)as i32,
         span,rank*20/span.max(1),self.legal,self.foes,self.hand,self.e,self.threat,self.life,self.pots,self.hp,
         b.energy,b.hand.len()as i32,b.potions.len()as i32,b.hp-self.hp,b.block-self.block,strength-self.s,dex,
         self.life-life,self.threat-pressure,self.foes-n,self.pots-b.potions.len()as i32,n,low,pressure,
         gap,gap.max(0),strength,stacks(&b.powers,"Weak"),(b.choice.is_some())as i32,
         (kind==1)as i32,(kind==2)as i32,(kind==3)as i32,(kind==4)as i32,(kind==5)as i32,
         attack,power,cost,damage,block,up,mech,reveal,vprep,aim.is_some()as i32,enemy_life,t,vul,weak,
         (enemy_life==low)as i32,(enemy_life>0&&damage+strength>=enemy_life)as i32,
         (damage+strength).min(enemy_life).max(0),block.min(gap.max(0)),(gap>0&&block+dex>=gap)as i32,
         b.energy-cost,(b.energy==0)as i32,(gap<=0)as i32,(self.hand-b.hand.len()as i32),self.e-b.energy]
    }
    pub(super) fn note(&self,node:&Frontier,step:usize,items:&mut Vec<Value>){
        if !node.path.is_empty(){
            let mut seq=node.path.clone();seq.push(node.next);
            items.push(json!([step,seq,&self.vector(node)[..]]));
        }
    }
}
