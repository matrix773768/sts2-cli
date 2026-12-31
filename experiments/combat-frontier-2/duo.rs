#![allow(dead_code)]
include!(concat!(env!("FRONT_BUILD"), "/engine.rs"));
include!("plan.rs");
include!("fast.rs");
use std::io::Write;

// OP4 timing from the public turn index, both enemies share player block.
// This clock is deterministic on these encounters. z=0 is the first hand.
#[derive(Clone,Copy,Default,Debug)]
struct Threat{hit:[u8;2],shield:[u8;2]}
fn enemy(i:u8,z:u8)->Threat{
    let m=(z%3)as usize;
    if i==7 {
        let s=3*((z+1)/3);
        Threat{hit:[[7+s,0],[0,16+s],[13+s,7+s]][m],
            shield:[6*(m==1)as u8,6*(m==0&&z>0)as u8]}
    }else {
        assert_eq!(i,8);
        let s=2*(z/3);
        Threat{hit:[if z==0{0}else{9+2*z},[13+s,4*(2+s),0][m]],
            shield:[0,8*(m==0&&z>0)as u8]}
    }
}
fn pays(r:[u8;2],h:[u8;2],d:u8,smear:bool)->f64{
    let [u,v]=r.map(|j|(j>0)as u8);
    if smear {((h[0]+h[1])as f64*(u+v)as f64/2.-d as f64).max(0.)}
    else{(u*h[0]+v*h[1]).saturating_sub(d)as f64}
}
#[derive(Clone,Copy,Debug,Default,Hash,Eq,PartialEq,PartialOrd,Ord)]
struct Fight{
    z:u8,hp:[u8;2],v:[u8;2],f:u8,b:Bag,
}
#[derive(Clone,Copy,Debug,Default,Hash,Eq,PartialEq,PartialOrd,Ord)]
struct Hand{
    g:Fight,q:[u8;2],h:Bag,e:u8,d:u8,
}
impl Fight{
    fn open(self,i:u8,h:Bag,b:Bag)->Hand{
        let mut q=enemy(i,self.z).shield;
        for j in 0..2{if self.hp[j]==0{q[j]=0}}
        Hand{g:Fight{b,..self},q,h,e:3,d:0}
    }
}
#[derive(Clone,Copy,Default,Debug,Eq,PartialEq)]
struct Point{
    x:[u8;2],need:[u8;2],shield:[u8;2],v:[u8;2],f:u8,
    guard:u8,rem:u8,used:Bag,extra:u8,w:u32,
}
impl Point{
    fn next(&self,s:Hand)->Fight{
        let hp=self.left(s.g.hp);
        let v=std::array::from_fn(|j|if hp[j]>0{self.v[j].saturating_sub(1)}else{0});
        Fight{z:s.g.z+1,hp,v,f:self.f,b:s.g.b}
    }
    fn left(&self,h:[u8;2])->[u8;2]{[h[0].saturating_sub(self.x[0]),h[1].saturating_sub(self.x[1])]}
    fn available(&self,h:[u8;2])->bool{self.need[0]<=h[0] && self.need[1]<=h[1]}
    fn raw(&self)->u32{if self.extra>0{self.w}else{self.w*16+6}}
    fn end_word(&self,s:Hand)->u32{
        // Real play stops at the lethal hit even when a longer forecast profile
        // would still have guard cards. The public prefix must remain executable.
        if self.left(s.g.hp)==[0,0]{
            let mut w=self.w;
            while matches!(w%16,5|13|14|15){w>>=4}
            return w
        }
        self.raw()
    }
}
fn gen(h:Bag,x:Point,reveal:bool,out:&mut Vec<Point>){
    out.push(x);
    if x.rem==0||x.extra!=0{return}
    for j in [0,1,2,4,5,6,7,8,9]{
        if h[j]<=x.used[j]{continue}
        let (c,hit,block,code)=primitive(j);
        if c>x.rem{continue}
        for k in 0..=usize::from(hit!=0){
            let mut b=x;
            b.w=b.w*16+code+k as u32;
            b.used[j]+=1;b.rem-=c;b.guard+=block;
            if hit>0{
                // Minimal live HP required on entering this segment for all its
                // target selections to exist, including the last possibly lethal hit.
                b.need[k]=b.x[k]+1;
                let damage=(hit+2*(x.f/3))*(2+u8::from(x.v[k]>0))/2;
                b.x[k]+=damage.saturating_sub(b.shield[k]);
                b.shield[k]=b.shield[k].saturating_sub(damage);
                if j==2{b.v[k]+=2}
            }
            if j==8{b.f+=3}
            if j==9{b.f+=1}
            if reveal && (j==6||j==7){b.extra=j as u8}
            gen(h,b,reveal,out)
        }
    }
}
// For fixed disposition of statuses and the same legal region, the dominated
// coordinate can be dropped from the forecast. Current segments include ties.
fn covers(x:&Point,y:&Point)->bool{
    x.v==y.v && x.f==y.f && x.x[0]>=y.x[0] && x.x[1]>=y.x[1] &&
        x.guard>=y.guard && x.need[0]<=y.need[0] && x.need[1]<=y.need[1]
}
type Points=Rc<Vec<Point>>;
#[derive(Clone,Copy,Eq,PartialEq,Hash)]
struct Key{h:Bag,q:[u8;2],v:[u8;2],f:u8,e:u8,draw:bool}
#[derive(Default)]
struct Alloc{
    table:Map<Key,Points>,
    raw:u64,
    kept:u64,
}
impl Alloc{
    fn options(&mut self,s:Hand,draw:bool)->Points{
        let key=Key{h:s.h,q:s.q,v:s.g.v,f:s.g.f,e:s.e,draw:draw&&(s.h[6]+s.h[7]>0)};
        if let Some(y)=self.table.get(&key){return y.clone()}
        let mut all=Vec::new();
        gen(s.h,Point{rem:s.e,v:s.g.v,f:s.g.f,shield:s.q,..Point::default()},key.draw,&mut all);
        self.raw+=all.len()as u64;
        let mut kept:Vec<Point>=Vec::new();
        all.sort_unstable_by_key(|x|x.raw());
        for x in all{
            if x.extra>0{
                if kept.iter().any(|y|y.extra==x.extra && y.used==x.used && y.v==x.v && y.x==x.x &&
                        y.need[0]<=x.need[0] && y.need[1]<=x.need[1] && y.shield==x.shield){continue}
            }else{
                if kept.iter().any(|y|y.extra==0&&covers(y,&x)){continue}
                kept.retain(|y|y.extra>0||!covers(&x,y))
            }
            kept.push(x)
        }
        self.kept+=kept.len()as u64;
        let r=Rc::new(kept);
        self.table.insert(key,r.clone());r
    }
}
fn extra_duo(a:u8,s:Hand,y:Point,mut accept:impl FnMut(Hand,f64)){
    assert!(y.extra>0);
    let h=delta(s.h,y.used);
    let mut b=s.g.b;
    if b==EMPTY{
        b=rest(a,y.f,h);b[y.extra as usize]-=1
    }
    let n=len(b);assert!(n>0);
    let hp=y.left(s.g.hp);assert!(hp!=[0,0]);
    for j in 0..10{
        if b[j]==0{continue}
        let mut z=Hand{g:Fight{z:s.g.z,hp,v:y.v,f:y.f,b},q:y.shield,h,e:y.rem,d:s.d+y.guard};
        z.h[j]+=1;z.g.b[j]-=1;
        accept(z,b[j]as f64/n as f64)
    }
}
include!("surface.rs");
include!("pair_act.rs");
include!("pair_score.rs");
