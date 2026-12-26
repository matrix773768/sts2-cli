
// Approximate finite lookahead. Only the public position crosses stdin.
// A Result abort never publishes an incomplete chance node or partial policy.
type Answer<T>=Result<T,()>;
#[derive(Default)]
struct Search{
    a:u8, model:u8, left:u64,
    tail:HashMap<(G,u8,u8,u8),f64>,
    pre:HashMap<(u8,G,B),f64>,opts:HashMap<(G,u8,u8),Menu>,
    draw:HashMap<(B,u8),Rc<Hands>>,visits:u64, edges:u64, hits:u64,
}
impl Search{
    fn leaf(&self,g:G,b:B)->f64{
        if self.model==0{return 0.}
        let eff=|j:usize| if g.h[j]==0{0.}else{
            (g.h[j] as f64+0.82*g.q[j]as f64-5.3*g.v[j]as f64).max(1.0)
        };
        let x=eff(0);let y=eff(1);
        let n=deck(self.a);
        let count=b.iter().sum::<u8>()as f64;
        let h=n[4]as f64;let bonus=(n[5]+n[7])as f64;
        let rate=13.0+5.1*h+0.6*bonus+2.5*(g.f/3)as f64;
        let quality=if count>=5.{
            (b[4]as f64*5./count-0.4*h)*12.+(b[0]as f64*5./count-2.)*2.
        }else{0.};
        let total=(x+y-quality).max(1.);
        if self.model==1{return total*0.55}
        let mut p=g;let mut sum=0.;
        for k in 0..10{
            let rem=total-rate*(k as f64+0.91);
            let alive=(0.5+rem/(rate*1.2)).clamp(0.,1.);
            if alive==0.{break}
            let (mut next,hit)=advance(p,0);
            let mut incoming=hit as f64;
            if p.i==4 && (p.s==0||p.m==2){
                let mut v=if p.m==0{1}else{0};
                if p.m==2{v=1}
                next.m=v;
                if k>0{incoming=if p.w>0{19.}else{11.}}
            }
            if x*y>0.{
                let mut best=0f64;
                for j in 0..2{
                    let mut t=p;t.h[j]=0;
                    let saved=incoming-advance(t,0).1 as f64;
                    let progress=rate*(k+1)as f64;
                    let chance=(0.5+(progress-[x,y][j])/(rate*1.3)).clamp(0.,1.);
                    best=best.max(chance*saved)
                }
                incoming-=best
            }
            sum+=alive*(incoming-3.4-bonus*1.65).max(0.5);
            p=next;
        }
        sum+total*0.012
    }
    fn before(&mut self,t:u8,g:G,b:B)->Answer<f64>{
        if t==0{
            if self.model==0{return Ok(0.)}
            let n=b.iter().sum::<u8>();
            let key=if n<5{(g,0,0,0)}else{(g,n,b[0],b[4])};
            if let Some(&v)=self.tail.get(&key){return Ok(v)}
            let v=self.leaf(g,b);
            if self.tail.len()<300000{self.tail.insert(key,v);}
            return Ok(v)
        }
        if let Some(&r)=self.pre.get(&(t,g,b)){self.hits+=1;return Ok(r)}
        let a=self.a;
        let list=self.draw.entry((b,g.f)).or_insert_with(||Rc::new(hands(a,g.f,b))).clone();
        let mut sum=0.;
        for &(h,r,p) in &list.1{
            let (val,_)=self.pick(t,g,h,r,3,0)?;
            sum+=val*p as f64;
        }
        let v=sum/list.0 as f64;
        self.pre.insert((t,g,b),v);Ok(v)
    }
    fn menu(&mut self,g:G,e:u8,d:u8)->Menu{
        let a=self.a;
        self.opts.entry((g,e,d)).or_insert_with(||{
            let mut r=vec![];
            generate(a,g,e,d,0,0,Z,&mut r);
            r.sort_unstable_by_key(|o|(o.c,o.g.h!=[0,0],cost(o.g),o.word));
            r.dedup_by_key(|o|(o.g,o.c,o.need,o.e,o.d,o.reveal));
            Rc::new(r)
        }).clone()
    }
    fn edge(&mut self,t:u8,o:Out,h:B,b:B)->Answer<f64>{
        if o.g.h==[0,0]{return Ok(0.)}
        if o.reveal{
            let kept=sub(h,o.need);
            let j=if o.word%16==13{7}else{6};
            let p=if b==Z{let mut x=fresh(self.a,o.g.f,kept);x[j]-=1;x}else{b};
            let n=p.iter().sum::<u8>();assert!(n>0);
            let mut v=0.;
            for j in 0..10{if p[j]>0{
                let mut hh=kept;hh[j]+=1;let mut r=p;r[j]-=1;
                v+=self.pick(t,o.g,hh,r,o.e,o.d)?.0*p[j]as f64
            }}
            return Ok(v/n as f64)
        }
        let mut y=o.g;
        if y.i==4&&(y.s==0||y.m==2){
            let mut v=0.;
            for j in 0..3{if j!=o.g.m{y.m=j;v+=self.before(t-1,y,b)?}}
            Ok(v*0.5)
        }else{self.before(t-1,y,b)}
    }
    fn pick(&mut self,t:u8,g:G,h:B,b:B,e:u8,d:u8)->Answer<(f64,u32)>{
        self.visits+=1;
        if self.visits>self.left||self.pre.len()>650000||self.opts.len()>120000{return Err(())}
        let mut best=f64::INFINITY;let mut path=0;
        let mut seen=[G::default();24];let mut n=0;
        let list=self.menu(g,e,d);
        for &o in list.iter(){
            if o.c as f64>best{break}
            if (0..10).any(|k|o.need[k]>h[k]){continue}
            if o.reveal && o.word>=16 && b!=Z && o.need[2]==0 && o.need[8]==0{continue}
            if !o.reveal{
                if seen[..n].iter().any(|y| y.f==o.g.f && y.w==o.g.w &&
                    (0..2).all(|j|y.h[j]==0 || y.h[j]<=o.g.h[j]&&y.v[j]>=o.g.v[j])
                ){continue}
                if n<seen.len(){seen[n]=o.g;n+=1}
            }
            self.edges+=1;
            let v=o.c as f64+self.edge(t,o,h,b)?;
            if v<best{best=v;path=o.word}
            if best==0.{break}
        }
        assert!(path!=0);Ok((best,path))
    }
}
fn main(){
    let mut z=Search::default();
    for line in io::stdin().lock().lines(){
        let st=Instant::now();
        let data=line.unwrap();
        if data=="clear"{z=Search::default();println!("ok");io::stdout().flush().unwrap();continue}
        let mut words=data.split_whitespace();
        let budget:u64=words.next().unwrap().parse().unwrap();
        let x:Vec<u8>=words.map(|s|s.parse().unwrap()).collect();
        assert_eq!(x.len(),37);
        if x[0]!=0{z=Search{a:x[1],model:x[36],..Search::default()}}
        assert_eq!((z.a,z.model),(x[1],x[36]));
        z.left=budget;z.visits=0;z.edges=0;z.hits=0;
        let t=x[2];assert!(t>0);
        let g=G{i:x[3],h:[x[4],x[5]],v:[x[6],x[7]],m:x[8],s:x[9],w:x[10],q:[x[11],x[12]],f:x[13]};
        let (v,p)=z.pick(t,g,x[24..34].try_into().unwrap(),x[14..24].try_into().unwrap(),x[34],x[35]).unwrap_or((-1.,0));
        println!("{} {} {} {} {} {} {} {}",p,v,z.visits,z.edges,z.hits,z.pre.len(),z.opts.len(),st.elapsed().as_nanos());
        io::stdout().flush().unwrap()
    }
}
