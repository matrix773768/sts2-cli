//! Public-history NoSL turn solver. No game seed, sampling or model.
use std::{collections::HashMap as Map,io::{self,BufRead,Write},rc::Rc,time::Instant,cmp::Ordering};
// Small keys only, HashMap still tests full key equality.
#[derive(Default)]
struct Fold(u64);
impl std::hash::Hasher for Fold{
    fn finish(&self)->u64{self.0}
    fn write(&mut self,b:&[u8]){
        for x in b.chunks(8){
            let mut a=[0;8];a[..x.len()].copy_from_slice(x);
            self.0=(self.0.rotate_left(9)^u64::from_le_bytes(a)).wrapping_mul(0x9e3779b97f4a7c15);
        }
    }
}
type HashMap<K,T>=Map<K,T,std::hash::BuildHasherDefault<Fold>>;
const N:usize=8;
const H:u64=360360;
#[derive(Copy,Clone,PartialEq,Eq,Debug)]
struct U([u64;N]);
const ZERO:U=U([0;N]);
const INF:U=U([u64::MAX;N]);
impl PartialOrd for U{fn partial_cmp(&self,b:&Self)->Option<Ordering>{Some(self.cmp(b))}}
impl Ord for U{fn cmp(&self,b:&Self)->Ordering{
    for j in (0..N).rev(){if self.0[j]!=b.0[j]{return self.0[j].cmp(&b.0[j])}}Ordering::Equal
}}
impl U{
    fn plus(&mut self,b:U,m:u64){
        assert!(m>0);
        if *self==INF||b==INF{*self=INF;return}
        let mut v=0u128;
        for j in 0..N{
            v+=self.0[j]as u128+b.0[j]as u128*m as u128;self.0[j]=v as u64;v>>=64
        }
        assert_eq!(v,0);assert_ne!(*self,INF)
    }
    fn mul(self,m:u64)->Self{if m==0{return ZERO}let mut v=ZERO;v.plus(self,m);v}
    fn half(&mut self){
        if *self==INF{return}
        assert_eq!(self.0[0]&1,0);let mut carry=0;
        for a in self.0.iter_mut().rev(){let n=*a<<63;*a=(*a>>1)|carry;carry=n}
    }
    fn text(self)->String{
        if self==INF{return "-".into()}
        let mut y=String::new();
        for &j in self.0.iter().rev(){if !y.is_empty(){y+=&format!("{j:016x}")}else if j!=0{y=format!("{j:x}")}}
        if y.is_empty(){y.push('0')}y
    }
}
#[derive(Clone,Copy)]
struct V{l:U,u:U,m:U}
const WIN:V=V{l:ZERO,u:ZERO,m:ZERO};
const MAX:V=V{l:INF,u:INF,m:INF};
impl V{
    fn add(&mut self,b:V,n:u64){self.l.plus(b.l,n);self.u.plus(b.u,n);self.m.plus(b.m,n)}
    fn paid(mut self,c:U)->Self{if c!=ZERO{self.l.plus(c,1);self.u.plus(c,1)}self}
    fn improve(&mut self,b:V)->bool{
        if (b.l,b.m)<(self.l,self.m){self.l=b.l;self.m=b.m}
        let better=b.u<self.u;self.u=self.u.min(b.u);better
    }
}
type B=[u8;10];
const Z:B=[0;10];
fn deck(a:u8)->B{
    let mut b=[5,4,1,1,0,0,0,0,0,0];
    match a{
        0=>(),1..=6=>b[3+a as usize]=1,
        7..=27=>{let mut n=7;for j in 4..10{for k in j..10{if a==n{b[j]+=1;b[k]+=1;return b}n+=1}}unreachable!()},
        28=>b[2]=0,29=>b[4]=3,30=>{b[4]=2;b[7]=1},31=>{b[5]=1;b[6]=1;b[8]=1},_=>unreachable!()
    }
    b
}
fn sub(mut b:B,r:B)->B{for j in 0..10{b[j]-=r[j]}b}
fn fresh(a:u8,spent:u8,r:B)->B{
    let mut b=deck(a);b[3]=r[3];b[8]-=spent/3;b[9]-=spent%3;sub(b,r)
}
fn factors(a:u8)->[u64;4]{
    let d=deck(a);let j=2520u64;
    match d[6]+d[7]{0=>[1;4],1=>[1,1,1,j],2=>[1,j,j*j,j*j*j],_=>unreachable!()}
}
fn comb(n:u8,k:u8)->u64{(1..=k as u64).fold(1,|y,j|y*(n as u64+1-j)/j)}
type Hands=(u64,Vec<(B,B,u64)>);
fn hands(a:u8,f:u8,mut b:B)->Hands{
    let n:u8=b.iter().sum();let mut p=Z;let mut k=5;
    if n<5{p=b;k-=n;b=fresh(a,f,b)}
    let den=comb(b.iter().sum(),k);let mut out=vec![];
    fn take(j:usize,b:B,p:B,k:u8,w:u64,h:B,out:&mut Vec<(B,B,u64)>){
        if k==0{
            let left=sub(b,h);let mut x=h;
            for i in 0..10{x[i]+=p[i]}out.push((x,left,w));return
        }
        if j==10{return}
        for c in 0..=b[j].min(k){let mut x=h;x[j]=c;take(j+1,b,p,k-c,w*comb(b[j],c),x,out)}
    }
    take(0,b,p,k,1,Z,&mut out);
    assert_eq!(out.iter().map(|v|v.2).sum::<u64>(),den);assert_eq!(H%den,0);(den,out)
}
#[derive(Copy,Clone,Debug,Default,Hash,Eq,PartialEq)]
struct G{i:u8,h:[u8;2],v:[u8;2],m:u8,s:u8,w:u8,q:[u8;2],f:u8}
fn advance(mut g:G,d:u8)->(G,u8){
    let m=g.m as usize;let s=g.s;
    g.m=(g.m+1)%3;g.q=[0,0];
    for j in 0..2{g.v[j]=if g.h[j]==0{0}else{g.v[j].saturating_sub(1)}}
    let mut loss=0;
    match g.i{
        7=>{
            if g.h[0]>0{loss+=[7+s,0,13+s][m];if m==0{g.q[0]=6}}
            if g.h[1]>0{loss+=[0,16+s,7+s][m];if m==2{g.q[1]=6}}
            if m==1{g.s+=3}
        },
        0=>{
            g.m=1+(m%3)as u8;
            loss=match m{0=>0,1|2=>8+s,_=>2*(6+s)};
            if m!=3{g.s+=2}
        },
        18=>{loss=[0,12,16][m];if m==0{g.q[0]=10}},
        4=>{
            loss=if g.w>0{[14,24,0][m]}else{[10,16,0][m]};
            g.w=g.w.saturating_sub(1);
            if m==2{g.w=3;g.s=1}
            g.m=if s==1{1-m as u8}else{m as u8};
        },
        19=>{
            g.m=(m+1)as u8;
            if g.h[0]>0&&m>0{loss+=11+2*(m as u8-1)}
            if g.h[1]>0{
                let b=2*(m/3)as u8;loss+=[13+b,4*(2+b),0][m%3];
                if m%3==2{g.q[1]=8}
            }
        },
        _=>unreachable!()
    }
    (g,loss.saturating_sub(d))
}
// hex digits S0 S1 B0 B1 D E H0 H1 I0 I1 P0 P1 R F V
#[derive(Copy,Clone,Debug,Default)]
struct Out{g:G,c:u8,word:u32,need:B,reveal:bool,e:u8,d:u8}
fn card(k:usize)->(u8,u8,u8,u8){
    match k{
        0=>(1,6,0,0),1=>(1,0,5,0),2=>(2,8,0,2),
        4=>(3,32,0,0),5=>(1,5,5,0),6=>(1,9,0,0),7=>(1,0,8,0),8=>(1,0,0,0),9=>(2,0,30,0),_=>unreachable!()
    }
}
fn generate(a:u8,g:G,e:u8,d:u8,c:u8,word:u32,n:B,r:&mut Vec<Out>){
    let (y,p)=advance(g,d);
    r.push(Out{g:y,c:c+p,word:word*16+6,need:n,..Out::default()});
    if e==0{return}
    let b=deck(a);
    for k in [0,1,2,4,5,6,7,8,9]{
        if (if k==8{g.f/3}else if k==9{g.f%3}else{n[k]})>=b[k]{continue}
        let (en,atk,guard,vul)=card(k);if en>e{continue}
        let def=d+if g.i==18&&g.m==2{guard*3/4}else{guard};
        let mut need=n;need[k]+=1;
        for j in 0..if atk==0{1}else{2}{
            let mut z=g;let mut block=def;let mut pay=c;
            let act=match k{0=>1+j,1=>5,2=>3+j,4=>7+j,5=>9+j,6=>11+j,7=>13,8=>14,9=>15,_=>unreachable!()};
            if k==8{z.f+=3}if k==9{z.f+=1}
            if atk!=0{
                if g.h[j]==0{continue}
                let x=(atk+2*(g.f/3))as u16;
                let mul=100;
                let damage=(x*if g.v[j]>0{3}else{2}*mul/200)as u8;
                z.q[j]=g.q[j].saturating_sub(damage);
                z.h[j]=g.h[j].saturating_sub(damage.saturating_sub(g.q[j]));
                if vul>0&&matches!(g.i,0|18)&&g.w>0{z.w=0}else{z.v[j]+=vul}
            }
            let w=word*16+act as u32;
            if z.h==[0,0]{r.push(Out{g:G::default(),c:pay,word:w,need,..Out::default()})}
            else if k==6||k==7{r.push(Out{g:z,c:pay,word:w,need,reveal:true,e:e-en,d:block})}
            else{generate(a,z,e-en,block,pay,w,need,r)}
        }
    }
}
fn cost(g:G)->i16{g.h[0]as i16+g.h[1]as i16-3*(g.v[0]+g.v[1])as i16}
type Menu=Rc<Vec<Out>>;
struct Solver{
    a:u8,pre:HashMap<(u8,G,B),V>,opts:HashMap<(G,u8,u8),Menu>,draw:HashMap<(B,u8),Rc<Hands>>,
    stats:[u64;10],unit:Vec<U>,mid:[u64;4],slim:bool,fast:bool
}
fn unit()->U{let mut a=ZERO;a.0[0]=1;a}
impl Solver{
    fn new(a:u8,t:u8,mode:u8)->Self{
        let mid=factors(a);
        let mut u=vec![unit()];
        for _ in 0..t{u.push(u.last().unwrap().mul(2*H*mid[3]))}
        u.last().unwrap().mul(100000);
        Self{a,pre:HashMap::default(),opts:HashMap::default(),draw:HashMap::default(),stats:[0;10],unit:u,mid,slim:mode!=2,fast:mode==1}
    }
    fn raise(&self,t:u8,e:u8)->U{self.unit[t as usize-1].mul(self.mid[e as usize])}
    fn pre(&mut self,t:u8,g:G,b:B)->V{
        if t==0{return V{l:ZERO,u:INF,m:unit()}}
        if let Some(&z)=self.pre.get(&(t,g,b)){self.stats[1]+=1;return z}
        let a=self.a;
        let list=self.draw.entry((b,g.f)).or_insert_with(||Rc::new(hands(a,g.f,b))).clone();
        let mut z=WIN;
        for &(h,r,p) in &list.1{
            self.stats[2]+=1;
            let y=self.pick(t,g,h,r,3,0,None).0;
            z.add(y,2*(H/list.0)*p)
        }
        self.pre.insert((t,g,b),z);z
    }
    fn menu(&mut self,g:G,e:u8,d:u8)->Menu{
        let n=&mut self.stats[0];let a=self.a;
        self.opts.entry((g,e,d)).or_insert_with(||{
            let mut r=vec![];
            generate(a,g,e,d,0,0,Z,&mut r);*n+=r.len()as u64;
            r.sort_unstable_by_key(|o|(o.c,cost(o.g),o.word));Rc::new(r)
        }).clone()
    }
    fn edge(&mut self,t:u8,o:Out,h:B,b:B,e:u8)->V{
        let paid=self.raise(t,e).mul(o.c as u64);
        if o.g.h==[0,0]{return WIN.paid(paid)}
        if o.reveal{
            assert!(e>o.e);
            let kept=sub(h,o.need);
            let j=if o.word%16==13{7}else{6};
            let p=if b==Z{let mut x=fresh(self.a,o.g.f,kept);x[j]-=1;x}else{b};
            let ratio=self.mid[e as usize]/self.mid[o.e as usize];
            let n=p.iter().sum::<u8>()as u64;assert!(n>0&&ratio%n==0);
            let mut v=WIN;
            for j in 0..10{if p[j]>0{
                let mut hh=kept;hh[j]+=1;let mut r=p;r[j]-=1;
                self.stats[7]+=1;v.add(self.pick(t,o.g,hh,r,o.e,o.d,None).0,ratio/n*p[j]as u64)
            }}
            return v.paid(paid)
        }
        let mut y=o.g;
        let mut v=if y.i==4&&(y.s==0||y.m==2)&&t>1{
            let mut a=WIN;
            for j in 0..3{if j!=o.g.m{y.m=j;self.stats[8]+=1;a.add(self.pre(t-1,y,b),1)}}
            a.l.half();a.u.half();a.m.half();a
        }else{self.pre(t-1,y,b)};
        if self.mid[e as usize]>1{let mut z=WIN;z.add(v,self.mid[e as usize]);v=z}
        v.paid(paid)
    }
    fn pick(&mut self,t:u8,g:G,h:B,b:B,e:u8,d:u8,mut report:Option<&mut Vec<(Out,V)>>)->(V,Out){
        let mut best=MAX;let mut act=Out::default();
        let slim=self.slim&&report.is_none();
        let mut seen=Vec::<G>::new();
        let scale=self.raise(t,e);
        for &o in self.menu(g,e,d).iter(){
            if slim&&o.c>0&&scale.mul(o.c as u64)>best.u{self.stats[3]+=1;break}
            if (0..10).any(|k|o.need[k]>h[k]){continue}
            self.stats[4]+=1;
            if slim && self.fast && o.reveal && o.word>=16 && b!=Z && o.need[2]==0 && o.need[8]==0{
                self.stats[5]+=1;continue
            }
            if slim&&!o.reveal{
                if seen.iter().any(|y| *y==o.g || (self.fast && (
                    y.h==[0,0] || y.f==o.g.f && y.w==o.g.w &&
                    (0..2).all(|j|y.h[j]==0 || y.h[j]<=o.g.h[j]&&y.v[j]>=o.g.v[j])
                ))){self.stats[5]+=1;continue}
                seen.push(o.g)
            }
            self.stats[6]+=1;
            let v=self.edge(t,o,h,b,e);
            if let Some(buf)=report.as_mut(){buf.push((o,v))}
            if best.improve(v){act=o}
            if slim&&best.u==ZERO{break}
        }
        assert!(best.l!=INF&&best.l<=best.u);
        if best.l==best.u{best.m=ZERO}
        (best,act)
    }
}
fn main(){
    let mut dp=None;
    for line in io::stdin().lock().lines(){
        let st=Instant::now();
        let x:Vec<u8>=line.unwrap().split_whitespace().map(|s|s.parse().unwrap()).collect();
        let t=x[2];
        if x[0]!=0{dp=Some(Solver::new(x[1],t,x[0]))}
        let z=dp.as_mut().unwrap();assert_eq!(z.a,x[1]);
        let g=G{i:x[3],h:[x[4],x[5]],v:[x[6],x[7]],m:x[8],s:x[9],w:x[10],q:[x[11],x[12]],f:x[13]};
        let b=x[14..24].try_into().unwrap();
        let mut full=Vec::new();
        let (v,o,den)=if x.len()==24{(z.pre(t,g,b),Out::default(),z.unit[t as usize])}
        else{let (v,o)=z.pick(t,g,x[24..34].try_into().unwrap(),b,x[34],x[35],if x[36]>0{Some(&mut full)}else{None});(v,o,z.raise(t,x[34]))};
        let ns=st.elapsed().as_nanos();z.stats[9]=z.pre.len()as u64;
        print!("{} {} {} {} {} {} ",v.l.text(),v.u.text(),v.m.text(),den.text(),o.word,o.c);
        for j in z.stats{print!("{j} ")}
        print!("{} {}",z.opts.len(),ns);
        for (a,w)in full{print!(" {} {} {} {}",a.word,a.c,w.l.text(),w.u.text())}
        println!();io::stdout().flush().unwrap()
    }
}
