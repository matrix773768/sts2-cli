//! Separate exact turn DP. Each cache is private to one invocation of Solver.
use std::collections::HashMap;
use std::io::{self,BufRead,Write};
use std::time::Instant;
use std::rc::Rc;
type B=[u8;4];
const BASE:B=[5,4,1,1];
const ZERO:B=[0;4];
#[derive(Copy,Clone,Hash,Eq,PartialEq,Debug,Default)]
struct G{ i:u8,h:[u8;2],v:[u8;2],m:u8,s:u8,w:u8,q:u8 }
#[derive(Clone,Copy,Debug,Default)]
struct Out{g:G,c:u8,word:u32,need:B}
fn cb(n:u8,k:u8)->u32{
    if k>n{return 0}
    (1..=k as u32).fold(1,|a,b|a*(n as u32+1-b)/b)
}
fn hands(mut b:B)->(u32,Vec<(B,B,u32)>){
    let mut prefix=ZERO;
    let mut k=5;
    let n=b.iter().sum::<u8>();
    if n<5 {prefix=b;k-=n;b=[5-b[0],4-b[1],1-b[2],0];}
    let den=cb(b.iter().sum(),k);
    let mut out=Vec::new();
    for s in 0..=b[0] {for d in 0..=b[1] {for a in 0..=b[2] {for c in 0..=b[3] {
        if s+d+a+c!=k {continue}
        let mut h=[s,d,a,c];let mut r=b;let mut weight=1;
        for j in 0..4{weight*=cb(b[j],h[j]);r[j]-=h[j];h[j]+=prefix[j]}
        out.push((h,r,weight))
    }}}}
    assert!(den>0);assert_eq!(den,out.iter().map(|r|r.2).sum());
    (den,out)
}
fn advance(mut g:G,block:u8)->(G,u8){
    let m=g.m;let s=g.s;
    let mut dmg=0;
    g.q=0;g.m=(m+1)%3;
    for j in 0..2{g.v[j]=if g.h[j]==0{0}else{g.v[j].saturating_sub(1)}}
    match g.i{
        0=>if m==1{g.s+=7}else{dmg=6+s},
        1=>match m{0=>dmg=13+s,1=>{dmg=7+s;g.q=6},_=>g.s+=3},
        2=>match m{0=>dmg=13+s,1=>dmg=4*(2+s),_=>{g.q=8;g.s+=2}},
        3=>{dmg=[0,8,14][m as usize];g.m=if m==1{2}else{1}},
        4=>{dmg=[9,12,7][m as usize]+s;if m==2{g.s+=3}g.w=(m==0)as u8;g.m=m;}, // tag excluded intent
        5=>for j in 0..2{if g.h[j]>0{dmg+=[0,12,8][(m as usize+3-j)%3]}},
        6=>{g.w=g.w.saturating_sub(1);
            if g.h.contains(&0)&&s==0{g.m=m;g.s=5;}
            else{for j in 0..2{if g.h[j]!=0{match (m as usize+j)%3{0=>dmg+=6+2*s,1=>dmg+=9+s,_=>g.w+=2}}}}
        },
        _=>unreachable!()
    }
    (g,dmg.saturating_sub(block))
}
// Enumerate before intersecting with hand. action digits S0=1,S1=2,B0=3,B1=4,D=5,EndTurn=6.
fn all(g:G,e:u8,d:u8,c:u8,w:u32,n:B,r:&mut Vec<Out>){
    if g.h==[0,0]{r.push(Out{g:G::default(),c,word:w,need:n});return}
    let (y,p)=advance(g,d);
    r.push(Out{g:y,c:c+p,word:w*10+6,need:n});
    if e==0{return}
    let mut nd=n;nd[1]+=1;
    all(g,e-1,d+if g.i==6&&g.w!=0{3}else{5},c,w*10+5,nd,r);
    for j in 0..2{
        if g.h[j]==0{continue}
        let spike=if g.i==5&&g.m as usize==j+1{2}else{0};
        for b in 0..=usize::from(e>=2&&n[2]==0){
            let mut z=g;let mut nn=n;nn[b*2]+=1;
            let factor=if g.i==3&&g.m!=0{70}else if g.i==4&&g.w>0{75}else{100};
            let dmg=([6u16,8][b]*if g.v[j]>0{3}else{2}*factor/200)as u8;
            z.q=g.q.saturating_sub(dmg);
            z.h[j]=z.h[j].saturating_sub(dmg.saturating_sub(g.q));
            z.v[j]+=2*b as u8;
            all(z,e-1-b as u8,d.saturating_sub(spike),c+spike.saturating_sub(d),w*10+(1+j+2*b)as u32,nn,r)
        }
    }
}
const INF:u128=u128::MAX;
#[derive(Copy,Clone,Debug)]
struct V{l:u128,u:u128,mass:u128}
const WIN:V=V{l:0,u:0,mass:0};
const OPEN:V=V{l:0,u:INF,mass:1};
impl V{
    fn add(&mut self,y:V,k:u128){
        self.l+=y.l*k;self.mass+=y.mass*k;
        if y.u==INF{self.u=INF}else if self.u!=INF{self.u+=y.u*k}
    }
    fn plus(mut self,c:u128)->V{
        self.l+=c;if self.u!=INF{self.u+=c}self
    }
}
struct Solver{
    unit:[u128;17],
    pre:HashMap<(u8,G,B),V>, draws:HashMap<B,Rc<(u32,Vec<(B,B,u32)>)>>,
    outs:HashMap<G,Rc<Vec<Out>>>, slim:bool, stats:[u64;8]
}
impl Solver{
    fn new(t:u8,slim:bool)->Self{
        let mut unit=[1u128;17];
        for j in 1..=t{
            unit[j as usize]=unit[j as usize-1]*match t-j{0=>924,n if n%2==1=>12,_=>2520};
        }
        assert!(unit[t as usize]<INF/10000);
        Self{unit,pre:HashMap::new(),draws:HashMap::new(),outs:HashMap::new(),slim,stats:[0;8]}
    }
    fn opts(&mut self,g:G)->Rc<Vec<Out>>{
        let stats=&mut self.stats;
        self.outs.entry(g).or_insert_with(||{
            let mut r=Vec::with_capacity(48);
            all(g,3,0,0,0,ZERO,&mut r);
            stats[0]+=r.len()as u64;
            r.sort_unstable_by_key(|z|(z.c,z.g.h[0]as i16+z.g.h[1]as i16-3*(z.g.v[0]+z.g.v[1])as i16,z.word));
            Rc::new(r)
        }).clone()
    }
    fn pre(&mut self,t:u8,g:G,b:B)->V{
        if t==0{return OPEN}
        if let Some(x)=self.pre.get(&(t,g,b)){self.stats[1]+=1;return *x}
        let list=self.draws.entry(b).or_insert_with(||Rc::new(hands(b))).clone();
        let ratio=self.unit[t as usize]/self.unit[t as usize-1];
        assert_eq!(ratio%list.0 as u128,0);
        let mut v=WIN;
        for &(h,r,w)in &list.1{
            self.stats[2]+=1;
            v.add(self.pick(t,g,h,r).0,ratio/list.0 as u128*w as u128);
        }
        self.pre.insert((t,g,b),v);v
    }
    fn edge(&mut self,t:u8,a:Out,r:B)->V{
        let mut y=a.g;
        if y.h==[0,0]{return WIN.plus(a.c as u128*self.unit[t as usize-1])}
        let next=if y.i!=4||t==1{self.pre(t-1,y,r)}
        else{
            let mut sum=WIN;
            for j in 0..3{if j!=a.g.m{y.m=j;sum.add(self.pre(t-1,y,r),1)}}
            assert!(sum.l%2==0&&sum.mass%2==0&&(sum.u==INF||sum.u%2==0));
            V{l:sum.l/2,u:if sum.u==INF{INF}else{sum.u/2},mass:sum.mass/2}
        };
        next.plus(a.c as u128*self.unit[t as usize-1])
    }
    fn pick(&mut self,t:u8,g:G,h:B,r:B)->(V,Out){
        let mut best=V{l:INF,u:INF,mass:INF};let mut act=Out::default();
        let mut seen=[G::default();64];let mut n=0;
        for &a in self.opts(g).iter(){
            if self.slim&&a.c as u128*self.unit[t as usize-1]>best.u{self.stats[3]+=1;break}
            if (0..3).any(|j|a.need[j]>h[j]){continue}
            self.stats[4]+=1;
            if self.slim{
                if seen[..n].iter().any(|y|if g.i<5{y.h[0]<=a.g.h[0]&&(y.h[0]==0||y.v[0]>=a.g.v[0])}else{*y==a.g}){self.stats[5]+=1;continue}
                seen[n]=a.g;n+=1;
            }
            self.stats[6]+=1;
            let v=self.edge(t,a,r);
            if (v.l,v.mass)<(best.l,best.mass){best.l=v.l;best.mass=v.mass}
            if v.u<best.u{best.u=v.u;act=a}
            if self.slim&&best.u==0{break}
        }
        assert!(best.l<=best.u&&best.l<INF);
        if best.l==best.u{best.mass=0}
        (best,act)
    }
}
fn main(){
    let mut session=None;
    for l in io::stdin().lock().lines(){
        let time=Instant::now();
        let x:Vec<u32>=l.unwrap().split_whitespace().map(|z|z.parse().unwrap()).collect();
        let t=x[1]as u8;
        if x[0]!=0{session=Some(Solver::new(t,x[0]==1))}
        let z=session.as_mut().unwrap();
        let g=G{i:x[2]as u8,h:[x[3]as u8,x[4]as u8],v:[x[5]as u8,x[6]as u8],m:x[7]as u8,s:x[8]as u8,w:x[9]as u8,q:x[10]as u8};
        let b=[x[11]as u8,x[12]as u8,x[13]as u8,x[14]as u8];
        let (v,a,scale)=if x.len()==15{(z.pre(t,g,b),Out::default(),z.unit[t as usize])}else{
            let h=[x[15]as u8,x[16]as u8,x[17]as u8,x[18]as u8];
            let (v,a)=if x.len()==19{z.pick(t,g,h,b)}else{
                let a=*z.opts(g).iter().find(|a|a.word==x[19]&&(0..3).all(|j|a.need[j]<=h[j])).unwrap();
                (z.edge(t,a,b),a)
            };
            (v,a,z.unit[t as usize-1])
        };
        z.stats[7]=z.pre.len()as u64;
        println!("{} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {}",v.l,v.u,v.mass,scale,a.word,a.c,z.stats[0],z.stats[1],z.stats[2],z.stats[3],z.stats[4],z.stats[5],z.stats[6],z.stats[7],z.outs.len(),time.elapsed().as_nanos());
        io::stdout().flush().unwrap()
    }
}
