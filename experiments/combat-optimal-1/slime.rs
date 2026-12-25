//! Conditional recursion with directed rounding and a constructive fallback.
use std::io::{self,BufRead,Write};
use std::collections::HashMap;
use std::time::Instant;
use std::rc::Rc;
type B=[u8;5];
const BASE:B=[5,4,1,1,0];
const K:u128=1<<34;
#[derive(Hash,Eq,PartialEq,Copy,Clone,Debug,Default)]
struct G{h:[u8;3],v:[u8;3],m:u8,twig:bool}
#[derive(Default,Copy,Clone,Debug)]
struct V(u128,u128);
impl V{
    fn add(&mut self,y:V,k:u128){self.0+=y.0*k;self.1+=y.1*k}
    fn avg(self,n:u128)->V{V(self.0/n,(self.1+n-1)/n)}
    fn use_it(&mut self,y:V){self.0=self.0.min(y.0);self.1=self.1.min(y.1)}
}
fn cb(n:u8,k:u8)->u128{(1..=k as u128).fold(1,|a,b|a*(n as u128+1-b)/b)}
fn total(b:B)->u8{b.iter().sum()}
fn draw(mut b:B,x:u8)->(u128,Vec<(B,B,u128)>){
    let mut p=[0;5];let mut k=5;
    if total(b)<5{p=b;k-=total(p);b=[5-p[0],4-p[1],1-p[2],0,x-p[4]]}
    let den=cb(total(b),k);
    let mut out=Vec::new();
    for s in 0..=b[0]{for d in 0..=b[1]{for a in 0..=b[2]{for c in 0..=b[3]{
        if s+d+a+c>k{continue}
        let z=k-s-d-a-c;if z>b[4]{continue}
        let mut h=[s,d,a,c,z];let mut r=b;let mut w=1;
        for j in 0..5{w*=cb(r[j],h[j]);r[j]-=h[j];h[j]+=p[j]}
        out.push((h,r,w))
    }}}}
    assert_eq!(den,out.iter().map(|a|a.2).sum());(den,out)
}
fn incoming(g:G)->u8{
    let mut p=0;
    if g.h[0]!=0&&g.m%2==0{p+=4}
    if g.h[2]!=0{p+=5}
    if g.h[1]!=0&&g.m>=2{p+=if g.twig{12}else{9}}
    p
}
fn tail(g:G,x:u8)->V{
    let mut need=0;let mut dmg=0;
    for j in 0..3{need+=(g.h[j]+5)/6;if g.h[j]>0{dmg+=[4,if g.twig{12}else{9},5][j]}}
    let mut n=x as u128;
    let mut turns=0;
    while need>0{
        let a=(10+n)/5+1;
        let b=a+(10+n+3*a+4)/5;
        turns+=b;n+=3*b;need=need.saturating_sub(3);
    }
    V(0,K*dmg*turns)
}
fn once(mut g:G,j:usize,b:bool)->G{
    let damage=if b{8}else{6}*if g.v[j]>0{3}else{2}/2;
    g.h[j]=g.h[j].saturating_sub(damage);
    if g.h[j]==0{g.v[j]=0}else if b{g.v[j]+=2}
    g
}
struct DP{
    pre:HashMap<(G,B,u8,u8),V>,hands:HashMap<(B,u8),Rc<(u128,Vec<(B,B,u128)>)>>,
    work:[u128;9],opt:bool,cap:usize,halt:bool
}
impl DP{
 fn new(cap:usize,opt:bool)->Self{Self{pre:HashMap::new(),hands:HashMap::new(),work:[0;9],opt,cap,halt:false}}
 fn pre(&mut self,t:u8,g:G,b:B,x:u8)->V{
    if t==0{return tail(g,x)}
    if self.halt{return tail(g,x)}
    if let Some(&v)=self.pre.get(&(g,b,x,t)){self.work[0]+=1;return v}
    if self.pre.len()>=self.cap{self.halt=true;return tail(g,x)}
    let k=(b,if total(b)<5{x}else{0});
    let q=self.hands.entry(k).or_insert_with(||Rc::new(draw(b,x))).clone();
    let mut sum=V(0,0);
    for &(h,r,w)in &q.1{
        self.work[1]+=1;
        sum.add(self.act(t,g,h,r,x,3,0,true),w)
    }
    let v=sum.avg(q.0);
    self.pre.insert((g,b,x,t),v);
    v
 }
 fn end(&mut self,t:u8,mut g:G,b:B,x:u8,d:u8)->V{
    self.work[2]+=1;
    let loss=K*incoming(g).saturating_sub(d)as u128;
    let l=g.h[0]!=0;let a=g.h[1]!=0;
    let p=g.m%2;let r=g.m/2;
    let y=x+u8::from(l&&p>0)+if a&&r==0{if g.twig{1}else{2}}else{0};
    for j in 0..3{g.v[j]=g.v[j].saturating_sub(1)}
    g.m=u8::from(l&&p==0)+2*u8::from(a&&r==0);
    let mut v=self.pre(t-1,g,b,y);
    if g.twig&&r==1&&a{
        self.work[3]+=1;g.m+=4;v.add(self.pre(t-1,g,b,y),1);v=v.avg(2)
    }
    V(loss+v.0,loss+v.1)
 }
 fn act(&mut self,t:u8,g:G,h:B,b:B,x:u8,e:u8,d:u8,fresh:bool)->V{
    self.work[4]+=1;
    if g.h==[0;3]{return V(0,0)}
    if e==0{return self.end(t,g,b,x,d)}
    let mut best=V(u128::MAX,u128::MAX);
    for a in 0..=1{
        if e<=a||h[(a*2)as usize]==0{continue}
        for j in [2,0,1]{if g.h[j]>0{
            let k=once(g,j,a==1);let mut r=h;r[(a*2)as usize]-=1;
            best.use_it(self.act(t,k,r,b,x,e-1-a,d,false));
            if self.opt&&best.1==0{return best}
        }}
    }
    if h[4]>0&&(!self.opt||fresh||total(b)==0){
        let mut p=b;let mut z=h;z[4]-=1;
        if total(p)==0{self.work[5]+=1;p=[5-z[0],4-z[1],1-z[2],0,x-1-z[4]]}
        let mut v=V(0,0);
        for j in 0..5{if p[j]>0{
            self.work[6]+=1;let mut r=p;r[j]-=1;let mut y=z;y[j]+=1;
            v.add(self.act(t,g,y,r,x-1,e-1,d,true),p[j]as u128)
        }}
        best.use_it(v.avg(total(p)as u128));
    }
    // D can be played last unless it enters the mid-turn shuffle.
    if h[1]>0&&(!self.opt||(total(b)==0&&e>1&&h[4]>0)){
        let mut y=h;y[1]-=1;
        best.use_it(self.act(t,g,y,b,x,e-1,d+5,false))
    }
    let block=d+if self.opt{5*e.min(h[1])}else{0};
    if !self.opt||K*(incoming(g).saturating_sub(block)as u128)<best.1{
        best.use_it(self.end(t,g,b,x,block))
    }else{self.work[7]+=1}
    best
 }
}
fn main(){
 let mut z=DP::new(1,true);
 for line in io::stdin().lock().lines(){
    let x:Vec<usize>=line.unwrap().split_whitespace().map(|x|x.parse().unwrap()).collect();
    if x[0]!=0{z=DP::new(x[1],x[0]==1)}
    let tm=Instant::now();
    let g=G{h:[x[3]as u8,x[4]as u8,x[5]as u8],m:x[6]as u8,twig:x[7]>0,..Default::default()};
    let v=if x.len()==8{z.pre(x[2]as u8,g,BASE,0)}else{
        let mut r=BASE;let mut h=[0;5];for j in 0..4{h[j]=x[8+j]as u8;r[j]-=h[j]}
        z.act(x[2]as u8,g,h,r,0,3,0,true)
    };
    z.work[8]=z.pre.len()as u128;
    print!("{} {} {} {} ",v.0,v.1,z.halt as u8,tm.elapsed().as_nanos());
    for y in z.work{print!("{} ",y)}println!();io::stdout().flush().unwrap()
 }
}
