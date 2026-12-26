const INF:f64=1e50;
#[derive(Default,Clone,Copy)]
struct Truth{cost:f64,open:f64,steps:f64}
impl Truth{
    fn add(&mut self,y:Truth,p:f64){self.cost+=y.cost*p;self.open+=y.open*p;self.steps+=y.steps*p}
}
#[derive(Default,Clone,Copy)]
struct Counters{
    picks:u64,edges:u64,hits:u64,menu_hits:u64,deals:u64,offered:u64,kept:u64,
    eligible:u64,solo:u64,cuts:u64,affected:u64,tests:u64,rule_ns:u64,bound_hits:u64,
    root_calls:u64,eligible_ns:u64,wide:u64,contested:u64,
}
#[derive(Default)]
struct Engine{
    deck:u8,prog:Program,mode:u8,n:usize,offset:u64,level:u8,profile:bool,
    val:HashMap<u64,f64>,real:HashMap<u64,Truth>,
    menus:HashMap<u64,Rc<Vec<Move>>>,
    dist:Vec<Option<(Rc<Hands>,Rc<Hands>)>>,
    cnt:Counters,top:Vec<(u32,f64)>,audit:Vec<Vec<u64>>,proof:HashMap<u64,u8>,under:bool,
}
impl Engine{
    fn deals(&mut self,b:B,all:bool)->Rc<Hands>{
        let k=bag(b);
        if self.dist[k].is_none(){
            let d=Rc::new(hands(self.deck,0,b));
            let s=if self.n==0{d.clone()}else{Rc::new(sample_hands(&d,self.n,self.offset))};
            self.dist[k]=Some((d,s));
        }
        let q=self.dist[k].as_ref().unwrap();
        if all{q.0.clone()}else{q.1.clone()}
    }
    fn before(&mut self,t:u8,g:G,b:B)->f64{
        if g.h==[0,0]{return 0.}
        if t==0{return INF}
        let k=(token(g)<<14)|(bag(b)as u64)<<5|t as u64;
        if let Some(&v)=self.val.get(&k){self.cnt.hits+=1;return v}
        let d=self.deals(b,false);let mut v=0.;
        for &(h,left,w)in &d.1{
            self.cnt.deals+=1;
            let (x,_)=self.pick(t,g,h,left,3,0,false,false,false,255);
            if x>=INF{v=INF;break}
            v+=x*w as f64/d.0 as f64
        }
        assert!(self.val.len()<6_000_000);
        self.val.insert(k,v);v
    }
    fn look(&mut self,t:u8,x:Move,h:B,b:B,e:u8,d:u8,current:bool,hp:u8)->f64{
        if x.p!=7{return x.c as f64+self.before(t-1,x.g,b)}
        let mut r=h;r[7]-=1;let den=b.iter().sum::<u8>();assert!(den>0&&e>0);
        let mut v=0.;
        for j in [0,1,2,3,7,8]{if b[j]>0{
            let mut hh=r;hh[j]+=1;let mut left=b;left[j]-=1;
            let (a,_)=self.pick(t,x.g,hh,left,e-1,d+8,current,true,false,hp);
            if a>=INF{return INF}
            v+=a*b[j]as f64/den as f64;
        }}
        v
    }
    fn pick(&mut self,t:u8,g:G,h:B,b:B,e:u8,d:u8,current:bool,after:bool,record:bool,hp:u8)->(f64,Move){
        if current{self.cnt.root_calls+=1}else{self.cnt.picks+=1}
        let mut legal=h;if hp<=3{legal[8]=0}
        let k=(token(g)<<17)|((bag(legal)as u64)<<8)|((e as u64)<<5)|d as u64;
        let ls=if let Some(z)=self.menus.get(&k){self.cnt.menu_hits+=1;z.clone()}else{
            let z=menu(&self.prog,g,legal,e,d);
            assert!(self.menus.len()<3_800_000);
            self.menus.insert(k,z.clone());z
        };
        let m=&ls[..];
        let mut best=INF;let mut win=Move::default();
        let mut bits=(1u32<<m.len())-1;
        let previous=self.cnt.eligible;
        if !current{
            self.cnt.offered+=m.len()as u64;
            if g.h.contains(&0){self.cnt.solo+=1}
            if m.len()>1{self.cnt.contested+=1}
            if self.profile||self.mode==1{bits=self.safe(t,g,b,m,bits)}
            if self.mode>=2 && !(self.mode==3 && after){
                bits=if self.mode<=3{fixed(m,self.level as usize)}else{self.select(t,g,h,b,m,after)};
            }
            self.cnt.kept+=bits.count_ones()as u64;
            if bits.count_ones()>2{self.cnt.wide+=1}
        }
        let watch=if self.profile && !self.under && self.cnt.eligible!=previous{
            self.under=true;Some(Instant::now())
        }else{None};
        // Finite HP only constrains the real segment. Rebuild its menu
        // without Blood when HP is low so no dead witness can dominate it.
        if h[7]>0{bits|=1<<m.len()}
        while bits!=0{
            let i=bits.trailing_zeros()as usize;bits&=bits-1;
            let x=if i==m.len(){Move{g,c:0,p:7}}else{m[i]};
            if !current&&x.p!=7&&x.c as f64>=best{continue}
            if !current{self.cnt.edges+=1}
            let v=self.look(t,x,h,b,e,d,current,hp);
            if record{self.top.push((x.p,v))}
            if v<best-1e-11{best=v;win=x}
        }
        if let Some(tic)=watch{self.under=false;self.cnt.eligible_ns+=tic.elapsed().as_nanos()as u64}
        (best,win)
    }
    // Full legal law, separate cache. The planner reopens the observed turn
    // even on a hand omitted by the quadrature. An unfinished path is flagged.
    fn actual(&mut self,t:u8,g:G,h:B,b:B,e:u8,d:u8)->Truth{
        let (v,x)=self.pick(t,g,h,b,e,d,true,d==8,false,255);
        if v>=INF{return Truth{open:1.,..Truth::default()}}
        self.execute(t,x,h,b,e,d)
    }
    fn execute(&mut self,t:u8,x:Move,h:B,b:B,e:u8,d:u8)->Truth{
        let mut z=Truth{cost:x.c as f64,open:0.,steps:1.};
        if x.p!=7{
            if x.hp()>0{z.add(self.price(t-1,x.g,b),1.)}
            return z
        }
        let den=b.iter().sum::<u8>();assert!(den>0);
        for j in 0..10{if b[j]>0{
            let mut hh=h;hh[7]-=1;hh[j]+=1;let mut left=b;left[j]-=1;
            z.add(self.actual(t,x.g,hh,left,e-1,d+8),b[j]as f64/den as f64)
        }}
        z
    }
    fn price(&mut self,t:u8,g:G,b:B)->Truth{
        if t==0{return Truth{open:1.,..Truth::default()}}
        let k=(token(g)<<14)|(bag(b)as u64)<<5|t as u64;
        if let Some(&v)=self.real.get(&k){return v}
        let d=self.deals(b,true);let mut sum=Truth::default();
        for &(h,r,w)in &d.1{sum.add(self.actual(t,g,h,r,3,0),w as f64/d.0 as f64)}
        self.real.insert(k,sum);sum
    }
}
