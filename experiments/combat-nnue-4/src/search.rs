// Search has no reference to either the outer random stream or the visit.
// One instance per immutable public context, network and search setting.
struct Advisor<'a>{
    inner:Data10<'a>, width:usize, n:u64, memo:HashMap<State,(Front,bool)>,
    asks:u64,hits:u64,votes:u64,choices:u64,verbose:bool
}
impl Advisor<'_>{
    fn choose(&mut self,s:State)->Option<(Front,bool)>{
        self.asks+=1;
        if let Some(&v)=self.memo.get(&s){self.hits+=1; return Some(v)}
        let menu=inventory(&mut self.inner.p,s,11,180)?;
        let free=menu.len()>1 && !forced_only(&s);
        let mut best=(i64::MAX,0);
        if free{
            self.choices+=1;
            // A deterministic subset. Preserve mu and use stable G1 order when narrow.
            let mut indices:Vec<usize>=(0..menu.len()).collect();
            if menu.len()>self.width{
                indices[1..].sort_by_cached_key(|&k|self.inner.price(menu[k]));
                indices.truncate(self.width);indices.sort_unstable();
            }
            for j in indices{
                let mut sum=0;
                for i in 0..self.n{
                    self.votes+=1;
                    let y=self.inner.proceed(menu[j],0,i,settings().salt,false)?;
                    assert!(y>=0);
                    sum+=y;
                    if sum>=best.0{break}
                }
                if sum<best.0{best=(sum,j)}
                if best.0==0{break}
            }
        }
        let ans=(menu[best.1],free);
        if self.verbose{println!("I {} {} {} {} {}",free as u8,best.1,ans.0.path,ans.0.len,write_state(s))}
        if self.memo.len()<12000{self.memo.insert(s,ans);}
        Some(ans)
    }
}
fn actual(g:&Game,t:&mut Data10,h:&mut Advisor,f:Front,mut d:u8,i:u64,salt:u64)->Option<i64>{
    let mut stream=stream(i,salt,12);
    let mut s=draw(g,f.m,&mut t.p.w,&mut stream);
    let mut paid=0;
    for _ in 0..96{
        if s.won(){return Some(paid)}
        if telegraph(g,&s).0>170{return None}
        let a=if d>0{let(a,free)=h.choose(s)?;d-=u8::from(free);a}else{t.default(s)?};
        paid+=i64::from(a.spent);
        s=draw(g,a.m,&mut t.p.w,&mut stream);
    }
    s.won().then_some(paid)
}
// Exact evaluation for small supports only. Count all integer masses, limit
// work, and reject on ANY unexpanded branch or overflow. No zero substitution.
fn gcd4(mut a:u128,mut b:u128)->u128{while b!=0{let c=a%b;a=b;b=c}a}
fn plus4((a,b):(u128,u128),(c,d):(u128,u128))->Option<(u128,u128)>{
    let m=gcd4(b,d);
    let x=a.checked_mul(d/m)?.checked_add(c.checked_mul(b/m)?)?;
    let y=b.checked_mul(d/m)?;
    let k=gcd4(x,y);Some((x/k,y/k))
}
fn exact4(g:&Game,t:&mut Data10,h:&mut Advisor,f:Front,d:u8,left:&mut usize,ttl:u8)->Option<(u128,u128)>{
    *left=left.checked_sub(1)?;
    let (den,law)=branches(g,f.m,false);
    if den==0||law.len()>128{return None}
    assert_eq!(den,law.iter().map(|v|v.1).sum::<u64>());
    let mut sum=(0,1);
    for (s,p) in law{
        if s.won(){continue}
        if ttl==0 || telegraph(g,&s).0>170{return None}
        let (a,free)=if d>0{h.choose(s)?}else{(t.default(s)?,false)};
        let tail=exact4(g,t,h,a,d-u8::from(free),left,ttl-1)?;
        let (x,y)=plus4(tail,(u128::try_from(a.spent).ok()?,1))?;
        sum=plus4(sum,(x.checked_mul(p as u128)?,y.checked_mul(den as u128)?))?;
    }
    Some(sum)
}
fn upgrade(g:&Game,initial:State,net:&Net,x:&mut Tokens){
    let visit=num(x);
    let phases:usize=num(x);
    let student=num::<u8>(x)!=0;
    let n:u64=num(x);let width:usize=num(x);
    let depth:u8=num(x);let pair:u8=num(x);
    let exact:usize=num(x);
    let mut visit=stream(0,visit,0);
    let mut t=setup(g,initial,net,true);
    let mut h=Advisor{inner:setup(g,initial,net,student),width,n,memo:HashMap::default(),
        asks:0,hits:0,votes:0,choices:0,verbose:pair==2};
    let mut s=initial;
    for j in 0..phases{
        let chosen:usize=num(x);let salt:u64=num(x);let mask:u32=num(x);let count:u64=num(x);
        let at=Instant::now();
        let menu=inventory(&mut t.p,s,11,180).unwrap();
        if mask!=0{
            assert!(menu.len()>1 && !forced_only(&s) && mask>>menu.len()==0);
            for (k,&f) in menu.iter().enumerate(){
                if mask>>k&1==0{continue}
                let mut values=Vec::new();
                if !f.m.state.won(){
                    for i in 0..count{
                        let y=actual(g,&mut t,&mut h,f,depth,i,salt);
                        values.push(y.unwrap_or(-1));
                        if pair>0{values.push(suffix(&mut t,f,i,salt).unwrap_or(-1));}
                    }
                }
                let mut left=exact;
                let (a,b)=if exact>0{exact4(g,&mut t,&mut h,f,depth,&mut left,96).unwrap_or((0,0))}else{(0,0)};
                print!("Y {j} {k} {} {} {} {} {a} {b} {}",f.path,f.len,f.spent,t.price(f),exact-left);
                for y in values{print!(" {y}")}
                println!();
            }
            println!("U {j} {} {} {} {} {} {} {}",code10(s),menu.len(),h.asks,h.hits,h.votes,h.choices,at.elapsed().as_nanos());
        }
        s=draw(g,menu[chosen].m,&mut t.p.w,&mut visit);
    }
    println!("N {} {} {} {} {} {}",h.asks,h.hits,h.votes,h.choices,t.cheap.len(),h.inner.cheap.len());
}
