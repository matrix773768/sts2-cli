// A profile is a feasible sequence up to the next observation. Damage is
// AFTER shields. need encodes prior target survival for ordered attacks.
#[derive(Copy,Clone,Default,Debug)]
struct Card {
    cost:u8,hit:u16,block:u16,count:u8,expose:u8,power:i16,
    burn:bool,draw:bool,pin:bool,area:bool,conditional:bool,bill:u16,temporary:bool,
}
type Hp=[u16;2];
#[derive(Default,Clone,Copy,PartialEq,Eq,Hash,Debug,Ord,PartialOrd)]
struct Body {hp:Hp, v:[u8;2], power:i16, z:u8}
#[derive(Default,Clone,Copy,Eq,PartialEq,Hash,Debug,Ord,PartialOrd)]
struct Room {g:Body,stock:Stock}
#[derive(Default,Clone,Copy,Eq,PartialEq,Hash,Debug,Ord,PartialOrd)]
struct Hand {room:Room,h:Bag,e:u8,shield:Hp,d:u16,expire:i16}
#[derive(Default,Clone,Copy,Debug)]
struct Act {
    used:Bag,gone:Bag,damage:Hp,need:Hp,v:[u8;2],shield:Hp,block:u16,e:u8,power:i16,expire:i16,
    end:u8,word:u64,paid:u16
}
impl Act{
    fn left(&self,h:Hp)->Hp {[h[0].saturating_sub(self.damage[0]),h[1].saturating_sub(self.damage[1])]}
    fn legal(&self,h:Hp)->bool {self.need[0]<=h[0]&&self.need[1]<=h[1]}
    fn covers(&self,y:&Act)->bool{
        self.end==0&&y.end==0&&self.v==y.v&&self.power==y.power&&self.gone==y.gone&&self.expire==y.expire&&
        self.damage[0]>=y.damage[0]&&self.damage[1]>=y.damage[1]&&self.block>=y.block&&
        self.need[0]<=y.need[0]&&self.need[1]<=y.need[1]&&self.paid<=y.paid
    }
    fn after(&self,s:Hand)->Room{
        let mut room=s.room;
        room.g.hp=self.left(room.g.hp);
        room.g.v=std::array::from_fn(|j|if room.g.hp[j]==0{0}else{self.v[j].saturating_sub(1)});
        room.g.power=self.power-self.expire-s.expire;
        room.g.z+=1; room.stock.a-=self.gone;
        room
    }
}
#[derive(Copy,Clone,Eq,PartialEq,Hash)]
struct Key {h:Bag,v:[u8;2],power:i16,shield:Hp,e:u8,draw:bool,frozen:bool,weak:bool,frail:bool}
type Menu=Rc<Vec<Act>>;
impl Engine {
    fn joint(&self,k:Key,x:Act,out:&mut Vec<Act>){
        out.push(x);
        if x.end!=0||x.word>>54!=0{return}
        for j in 0..self.cards.len(){
            let c=self.cards[j];
            if n(k.h,j)<=n(x.used,j)||c.cost>x.e||k.frozen&&c.power>0&&c.hit==0{continue}
            for side in 0..=usize::from(self.dual&&!c.area&&(c.hit>0||c.expose>0)){
                let mut y=x;
                y.word=(y.word<<6)+(j*2+side+1)as u64;
                y.used+=one(j);y.e-=c.cost;
                if c.burn{y.gone+=one(j)}
                if c.block>0{y.block+=((c.block as i32+self.dex as i32).max(0)*
                    if k.frail{3}else{4}/4)as u16}
                y.paid+=c.bill;
                if c.hit>0||c.expose>0{
                    if !c.area{y.need[side]=x.damage[side]+1}
                    for i in 0..2{
                        if i!=side&&!c.area{continue}
                        let hits=if c.conditional&&x.v[i]==0{1}else{c.count};
                        let hit=if c.hit==0{0}else{((c.hit as i32+x.power as i32).max(0)
                            *if k.weak{3}else{4}*if x.v[i]>0{3}else{2}/8)as u16};
                        let damage=hit*hits as u16;
                        y.damage[i]+=damage.saturating_sub(y.shield[i]);
                        y.shield[i]=y.shield[i].saturating_sub(damage);
                        if !k.frozen{y.v[i]+=c.expose}
                    }
                }
                if !k.frozen{y.power+=c.power;if c.temporary{y.expire+=c.power}}
                if c.pin||k.draw&&c.draw{y.end=j as u8+1}
                self.joint(k,y,out)
            }
        }
    }
    fn menu(&mut self,s:Hand,draw:bool,frozen:bool)->Menu{
        let g=s.room.g;
        let key=Key{h:s.h,v:g.v,power:g.power,shield:s.shield,e:s.e,draw:draw&&s.h&self.draw_mask!=0,
            frozen,weak:g.z<self.weak,frail:g.z<self.frail};
        if self.cache{if let Some(v)=self.menus.get(&key){return v.clone()}}
        let mut all=Vec::new();
        self.joint(key,Act{e:s.e,power:g.power,v:g.v,shield:s.shield,..Act::default()},&mut all);
        self.generated+=all.len()as u64;
        let mut kept:Vec<Act>=Vec::new();
        // The stock and terms after a completed hand depend on exhausted cards
        // but not on the use order of otherwise discarded cards.
        all.sort_unstable_by_key(|m|m.word);
        for m in all{
            if m.end==0{
                if kept.iter().any(|y|y.covers(&m)){continue}
                kept.retain(|y|!m.covers(y));
            }else if kept.iter().any(|y|y.end==m.end&&y.used==m.used&&y.damage==m.damage&&y.v==m.v&&
                y.power==m.power&&y.paid==m.paid&&y.shield==m.shield&&y.need[0]<=m.need[0]&&y.need[1]<=m.need[1]){continue}
            kept.push(m)
        }
        self.kept+=kept.len()as u64;
        let v=Rc::new(kept);
        if self.cache{self.menus.insert(key,v.clone());}
        v
    }
}
