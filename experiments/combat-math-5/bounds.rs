// Offline checker. No Search, evaluation, budget cutoffs in a returned number,
// or x2 action generator. Unbounded HP. Upper policies MUST finish by t.
const SCALE:u64=1_000_000_000_000;
const INF:u64=5_000*SCALE;
#[derive(Clone,Copy)]
struct I(u64,u64);
impl I{
    fn plus(self,c:u8)->Self{let x=c as u64*SCALE;I(self.0+x,(self.1+x).min(INF))}
    fn offer(&mut self,v:I){self.0=self.0.min(v.0);self.1=self.1.min(v.1)}
    fn add(&mut self,v:I,w:u64){
        self.0+=v.0*w;
        self.1=if self.1==u64::MAX||v.1==INF{u64::MAX}else{self.1+v.1*w}
    }
    fn div(self,d:u64)->Self{I(self.0/d,if self.1==u64::MAX{INF}else{(self.1+d-1)/d})}
}
#[derive(Copy,Clone)]
struct End{g:G,h:B,e:u8,d:u8,c:u8,word:u32}
fn better(a:End,b:End)->bool{
    a.c<=b.c && a.g.w<=b.g.w && (0..2).all(|j|a.g.h[j]==0||
        a.g.h[j]<=b.g.h[j]&&a.g.v[j]>=b.g.v[j])
}
#[derive(Default)]
struct Proof{
    a:u8,p:Program,
    mem:HashMap<(G,B,u8),I>,
    deals:HashMap<B,Rc<Hands>>,
    menus:HashMap<(G,B,u8,u8,bool),Rc<Vec<End>>>,
    calls:u64,checks:u64
}
impl Proof{
    fn before(&mut self,t:u8,g:G,b:B)->I{
        if t==0{return I(0,INF)}
        if let Some(&v)=self.mem.get(&(g,b,t)){return v}
        assert!(self.mem.len()<4_500_000);
        let a=self.a;
        let deals=self.deals.entry(b).or_insert_with(||Rc::new(hands(a,0,b))).clone();
        let mut value=I(0,0);
        for &(h,r,w) in &deals.1{value.add(self.pick(t,g,h,r,3,0),w)}
        let v=value.div(deals.0);self.mem.insert((g,b,t),v);v
    }
    fn emit(&self,o:End,all:bool,empty:bool,out:&mut Vec<End>){
        let End{g,h,e,d,c,word}=o;
        let (y,l)=advance(g,d);
        let a=End{g:y,c:c+l,word:word*16+6,..o};
        if all{out.push(a)}
        else if !out.iter().any(|&b|b.word%16!=13&&better(b,a)){
            out.retain(|&b|b.word%16==13||!better(a,b));out.push(a)
        }
        for slot in &self.p.slots[..self.p.len]{
            if h[slot.k]==0||slot.op.fee>e{continue}
            // At nonempty bag and initial energy >0 R may precede any other
            // action. The only later choice at e=0 is Blood, no R remaining.
            if !all && !empty && slot.k==7 && word!=0 {continue}
            for j in 0..if slot.op.base==0{1}else{2}{
                if slot.op.base!=0&&g.h[j]==0{continue}
                let(y,ee,dd,paid)=Program::apply(g,e,d,*slot,j);
                let mut r=h;r[slot.k]-=1;
                let z=End{g:y,h:r,e:ee,d:dd,c:c+paid,word:word*16+slot.code+j as u32};
                if y.h==[0,0]{out.push(z)}
                else if slot.k==7{
                    if all||!out.iter().any(|a|a.word%16==13&&a.g==z.g&&a.h==r&&a.c==z.c){
                        out.push(z)
                    }
                }else{self.emit(z,all,empty,out)}
            }
        }
    }
    fn take(&mut self,t:u8,o:End,b:B)->I{
        self.checks+=1;
        if o.g.h==[0,0]{return I(0,0).plus(o.c)}
        if o.word%16!=13{return self.before(t-1,o.g,b).plus(o.c)}
        let p=midpool(self.a,0,o.h,b);let mut value=I(0,0);
        for j in 0..10{if p[j]>0{
            let mut h=o.h;h[j]+=1;let mut r=p;r[j]-=1;
            value.add(self.pick(t,o.g,h,r,o.e,o.d),p[j]as u64)
        }}
        value.div(p.iter().sum::<u8>()as u64).plus(o.c)
    }
    fn pick(&mut self,t:u8,g:G,h:B,b:B,e:u8,d:u8)->I{
        self.calls+=1;
        let key=(g,h,e,d,b==Z);
        let m=if let Some(q)=self.menus.get(&key){q.clone()}else{
            let mut out=Vec::new();self.emit(End{g,h,e,d,c:0,word:0},false,b==Z,&mut out);
            out.sort_unstable_by_key(|o|(o.c,o.g.h!=[0,0],o.g.h[0]+o.g.h[1]));
            let m=Rc::new(out);assert!(self.menus.len()<1_000_000);
            self.menus.insert(key,m.clone());m
        };
        let mut best=I(INF,INF);
        for &o in m.iter(){
            if o.c as u64*SCALE>=best.1{break}
            best.offer(self.take(t,o,b))
        }
        best
    }
}
fn main(){
    for line in io::stdin().lock().lines(){
        let start=Instant::now();
        let x:Vec<u8>=line.unwrap().split_whitespace().skip(1).map(|s|s.parse().unwrap()).collect();
        let a=x[1];assert!(a==4||a==12);let mut z=Proof{a,p:Program::lower(deck(a)),..Proof::default()};
        let g=G{i:x[3],h:[x[4],x[5]],v:[x[6],x[7]],m:x[8],s:x[9],w:x[10],q:[x[11],x[12]],f:x[13]};
        let b:B=x[14..24].try_into().unwrap();let h:B=x[24..34].try_into().unwrap();
        assert!(matches!(g.i,0|7)&&g.f==0&&g.s<=20&&x[2]<=16);
        let mut out=Vec::new();z.emit(End{g,h,e:x[34],d:x[35],c:0,word:0},true,b==Z,&mut out);
        let mut best=I(INF,INF);
        for o in out{
            let v=z.take(x[2],o,b);best.offer(v);print!("{} {} {} {} |",o.word,o.c,v.0,v.1)
        }
        println!("{} {} {} {} {} {} {}",best.0,best.1,z.mem.len(),z.menus.len(),z.calls,z.checks,start.elapsed().as_nanos());
        io::stdout().flush().unwrap()
    }
}
