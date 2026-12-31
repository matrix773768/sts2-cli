use std::collections::{HashMap, BTreeMap};
use allocation::{Supply,Bid};
// S D H P R, 4-bit counts. 0 means no pin; actions 1..5, 31..35 label Headbutt + choice.
fn count(z:u32,j:u8)->u32{z>>(4*(j-1))&15}
fn one(j:u8)->u32{1<<(4*(j-1))}
fn size(z:u32)->u32{(1..=5).map(|j|count(z,j)).sum()}
fn bin(n:u32,k:u32)->u32{if k>n{return 0}(0..k).fold(1,|v,j|v*(n-j)/(j+1))}
fn subsets(b:u32,k:u32)->Vec<(u32,u32)>{
    fn rec(out:&mut Vec<(u32,u32)>,b:u32,j:u8,left:u32,h:u32,w:u32){
        if left==0{out.push((h,w));return}
        if j>5{return}
        for x in 0..=left.min(count(b,j)){
            rec(out,b,j+1,left-x,h+x*one(j),w*bin(count(b,j),x))
        }
    }
    let mut v=vec![];rec(&mut v,b,1,k,0,1);v
}
#[derive(Clone,Copy,Eq,PartialEq,Ord,PartialOrd,Hash,Debug)]
struct Turn{hp:u8,z:u8,hand:u32,bag:u32,top:u8,e:u8,block:u8,near:u8}
fn hit(z:u8)->u8{if z%3==1{0}else{6+7*((z+1)/3)}}
fn menu(s:Turn,deck:u32)->Vec<u8>{
    let mut v=vec![0];
    if s.e==0{return v}
    for j in 1..=5{
        if count(s.hand,j)==0{continue}
        let discard=deck-s.hand-s.bag;
        if j==3&&s.hp>9&&discard>0{
            for k in 1..=5{if count(discard,k)>0{v.push(30+k)}}
        }else{v.push(j)}
    }
    v
}
struct Lab{deck:u32,span:u8,forget:bool,horizon:u8,
    prices:HashMap<Turn,f64>,deals:HashMap<(u32,u8),Vec<(u32,u32,f64)>>}
impl Lab{
    fn normal(&mut self,b:u32,top:u8)->Vec<(u32,u32,f64)>{
        if let Some(r)=self.deals.get(&(b,top)){return r.clone()}
        let (fixed,src,need)=if size(b)<5{(b,self.deck-b,5-size(b))}
            else if top>0{(one(top),b-one(top),4)}else{(0,b,5)};
        let n=bin(size(src),need);
        let r:Vec<_>=subsets(src,need).into_iter().map(|(h,m)|(fixed+h,src-h,m as f64/n as f64)).collect();
        self.deals.insert((b,top),r.clone());r
    }
    fn edges(&mut self,s:Turn,a:u8,physical:bool)->(u8,Vec<(Turn,f64)>){
        if a==0{
            let paid=hit(s.z).saturating_sub(s.block);
            let full=physical||s.near>0;
            let b=if full{s.bag}else{self.deck};
            let top=if physical||(full&&!self.forget){s.top}else{0};
            let near=if physical{self.span}else{s.near.saturating_sub(1)};
            return (paid,self.normal(b,top).into_iter().map(|(hand,bag,p)|
                (Turn{hp:s.hp,z:s.z+1,hand,bag,top:0,e:3,block:0,near},p)).collect())
        }
        let card=if a>30{3}else{a};
        let damage=[0,6,0,9,9,0][card as usize];
        if s.hp<=damage{return(0,vec![])}
        let mut t=Turn{hand:s.hand-one(card),hp:s.hp-damage,e:s.e-1,block:s.block+[0,0,5,0,0,8][card as usize],..s};
        if a>30{assert_eq!(s.top,0);t.top=a-30;t.bag+=one(t.top);}
        if card>=4{
            if t.bag==0{t.bag=self.deck-s.hand}
            if t.bag!=0{
                let n=size(t.bag);
                let mut law=vec![];
                for j in 1..=5{
                    let k=count(t.bag,j);
                    if k==0||t.top!=0&&t.top!=j{continue}
                    let p=if t.top!=0{1.}else{k as f64/n as f64};
                    law.push((Turn{bag:t.bag-one(j),hand:t.hand+one(j),top:0,..t},p))
                }
                return(0,law)
            }
        }
        (0,vec![(t,1.)])
    }
}
impl Supply for Lab{
    type State=Turn;type Act=u8;type Menu=Box<Vec<u8>>;
    fn menu(&mut self,s:&Turn)->Self::Menu{Box::new(menu(*s,self.deck))}
    fn continuation(&mut self,s:&Turn)->Option<f64>{
        if s.z>=self.horizon{return Some(s.hp as f64*1.1+10.)}
        self.prices.get(s).copied()
    }
    fn remember(&mut self,s:&Turn,b:&Bid<u8>){self.prices.insert(*s,b.total);}
    fn prefer(&self,s:&Turn,x:&Bid<u8>,y:&Bid<u8>)->bool{
        let rank=|b:&Bid<u8>|{
            let k=if b.act>30{3}else{b.act};
            let hit=[0,6,0,9,9,0][k as usize];
            ((b.total*1e9).round()as i64,hit<s.hp,b.act==0,9-hit,b.act)
        };
        rank(x)<rank(y)
    }
    fn observations(&mut self,s:&Turn,a:u8,mut offer:impl FnMut(&mut Self,f64,f64,Option<&Turn>)){
        let (pay,law)=self.edges(*s,a,false);
        if law.is_empty(){offer(self,1.,pay as f64,None)}
        for (t,p)in law{offer(self,p,pay as f64,Some(&t))}
    }
}
fn main(){
    let v:Vec<u32>=std::env::args().skip(1).map(|s|s.parse().unwrap()).collect();
    let (deck,hp,z,span,forget)=(v[0],v[1]as u8,v[2]as u8,v[3]as u8,v[4]!=0);
    let mut p=Lab{deck,span,forget,horizon:z+7,prices:HashMap::new(),deals:HashMap::new()};
    let mut stack=BTreeMap::new();
    for (hand,bag,m) in p.normal(deck,0){let s=Turn{hand,bag,z,hp,top:0,block:0,e:3,near:span};stack.insert((z,0,s),m);}
    let mut cost=0.;let mut end=0.;
    while let Some(((_,_,s),mass))=stack.pop_first(){
        assert!(s.z<z+7);
        let b=allocation::allocate(&mut p,&s);
        let bids=menu(s,deck).iter().map(|&a|format!("{}:{:.12}",a,allocation::price(&mut p,&s,a).total)).collect::<Vec<_>>().join(" ");
        let (paid,law)=p.edges(s,b.act,true);
        cost+=paid as f64*mass;
        if law.is_empty(){end+=mass}
        println!("row,{},{},{},{},{},{},{},{:.17},{},{},{},{}",s.z,s.hp,s.hand,s.bag,s.top,s.e,s.block,mass,b.act,paid,b.total,bids);
        for(t,w)in law{*stack.entry((t.z,3-t.e,t)).or_default()+=w*mass;}
    }
    assert!((end-1.).abs()<1e-9);
    println!("done,{cost:.14},{end},{}",p.prices.len())
}
