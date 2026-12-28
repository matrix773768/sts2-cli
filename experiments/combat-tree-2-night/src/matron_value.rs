type Cap=[u16;61];
struct Upper{win:Cap,max:u8}
type Caps=HashMap<Key,Upper>;
#[derive(Clone,Copy,Debug,Default,Ord,PartialOrd,Eq,PartialEq)]
struct Score{w:u128,r:u128}
impl Score{
    fn add(&mut self,other:Self,n:u64){
        self.w+=other.w*n as u128;
        self.r+=other.r*n as u128;
    }
    fn prefer(self,v:Self,cash:bool)->bool{
        if !cash{return self>v}
        (128*self.w+self.r,self)>(128*v.w+v.r,v)
    }
}
fn backward(layers:&[Layer],store:&Cases)->(Vec<Caps>,Vec<u128>){
    assert!(layers.last().unwrap().is_empty());
    let n=layers.len()-1;
    let mut bound:Vec<Caps>=(0..=n).map(|i|Caps::with_capacity(layers[i].len())).collect();
    let mut denom=vec![1u128;n+1];let start=Instant::now();
    for i in (0..n).rev(){
        let mut live=0usize;
        let mut scale=0;
        let mut nmax=0;
        for (&(q,b),v)in &layers[i]{
            let h=v.points.iter().map(|x|x.0).max().unwrap();
            let mut caps=[0u16;61];
            let law=&store.draws[&b];
            if scale==0{scale=law.den}
            assert_eq!(scale,law.den);
            for r in &law.rows{
                for a in &store.patterns[&(q,r.h)]{
                    let d=a.d as u16;
                    let cost=a.c as usize;
                    if cost>0{
                        let top=cost.min(h as usize);
                        caps[1..=top].iter_mut().for_each(|m|*m=(*m).max(d))
                    }
                    if a.c>=h{continue}
                    let next=&bound[i+1][&(a.st,r.b)];
                    assert!(h-a.c<=next.max);
                    for x in (cost+1)..=h as usize{
                        caps[x]=caps[x].max(d+next.win[x-cost]);
                    }
                }
            }
            nmax=nmax.max(caps[h as usize]);
            live+=usize::from(v.points.iter().any(|&(life,foe)|caps[life as usize]>=u16::from(foe)));
            bound[i].insert((q,b),Upper{win:caps,max:h});
        }
        denom[i]=denom[i+1].checked_mul(scale as u128).unwrap();
        println!("L {} {} {} {} {} {}",i+1,layers[i].len(),live,nmax,denom[i],start.elapsed().as_millis());
    }
    (bound,denom)
}
type Node=(Key,u8,u8);
struct Plan<'a>{
    cash:bool,cache:&'a Cases,lim:&'a[Caps],den:&'a[u128],
    memo:Vec<HashMap<Node,Score>>, hits:usize, edges:usize,choices:usize,
}
impl Plan<'_>{
    fn val(&mut self,i:usize,k:Key,h:u8,p:u8)->Score{
        let u=&self.lim[i][&k];assert!(h<=u.max);
        if u.win[h as usize]<u16::from(p){return Score::default()}
        if let Some(v)=self.memo[i].get(&(k,h,p)){self.hits+=1;return *v}
        let law=&self.cache.draws[&k.1];
        let mut result=Score::default();
        for r in &law.rows{
            let (_,v)=self.choice(i,k.0,h,p,r);
            result.add(v,r.n);
        }
        assert!(result.w>0 && result.w<=self.den[i] && result.r<=result.w*h as u128);
        self.memo[i].insert((k,h,p),result);
        result
    }
    fn choice(&mut self,i:usize,q:Facts,h:u8,p:u8,r:&Hand)->(Edge,Score){
        let choices=&self.cache.patterns[&(q,r.h)];
        let mut win=(choices[0],Score::default());
        self.choices+=1;self.edges+=choices.len();
        for &a in choices{
            let v=if p<=a.d{Score{w:self.den[i+1],r:h as u128*self.den[i+1]}}
                else if h<=a.c{Score::default()}
                else{self.val(i+1,(a.st,r.b),h-a.c,p-a.d)};
            if v.prefer(win.1,self.cash){win=(a,v)}
            if i==0{println!("ROOT {} {} {} {} {} {}",a.path,a.d,a.c,self.den[0],v.w,v.r)}
        }
        win
    }
}
fn solve(b:&Bound,layers:&[Layer],store:&Cases,mode:&str){
    let at=Instant::now();
    let (lim,den)=backward(layers,store);
    for cash in [false,true]{
        if mode=="walk"||mode=="oracle"||mode=="replay"||mode=="ask"{if cash{break}}
        if cash && mode=="value"{break}
        let mut p=Plan{cash,cache:store,lim:&lim,den:&den,hits:0,edges:0,choices:0,
             memo:(0..den.len()).map(|_|HashMap::new()).collect()};
        let root=(info(b.s),START);
        let v=p.val(0,root,60,233);
        let counts=p.memo.iter().map(|z|z.len().to_string()).collect::<Vec<_>>().join(" ");
        println!("M {cash} {counts}");
        if !cash{
            if mode=="oracle"||mode=="walk"||mode=="replay"{walk(b,&mut p,mode)}
            if mode=="ask"{stream(b,&mut p)}
        }
        println!("V {cash} {} {} {} {} {} {} {} {}",den[0],v.w,v.r,p.hits,p.edges,p.choices,at.elapsed().as_millis(),lim[0][&root].win[60]);
    }
}
