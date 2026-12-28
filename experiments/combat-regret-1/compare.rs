struct Choice{cost:u64,den:u64,law:Mass}
fn unpack(g:&Game,s:State,word:u128,n:usize,physical:bool)->Choice{
    let (m,c)=advance(g,s,&word.to_le_bytes()[..n],true);
    let (den,arr)=public_law(g,m,6000,physical).unwrap_or_default();
    if arr.len()>6000&&!physical{return Choice{cost:c*UNIT,den:0,law:vec![]}}
    let mut map=HashMap::<State,usize>::default();
    let mut law=Mass::new();
    for (y,w)in arr{
        if let Some(&u)=map.get(&y){law[u].1+=w}
        else{map.insert(y,law.len());law.push((y,w))}
    }
    law.sort_by_key(|z|std::cmp::Reverse(z.1));
    Choice{cost:c*UNIT,den,law}
}
fn equivalent(a:&Choice,b:&Choice){
    assert_eq!(a.cost,b.cost);
    if a.den==0{return}
    let mut set=HashMap::<State,i128>::default();
    for (y,w)in &a.law{*set.entry(*y).or_default()+=i128::from(*w)*b.den as i128}
    for (y,w)in &b.law{*set.entry(*y).or_default()-=i128::from(*w)*a.den as i128}
    assert!(b.den>0&&set.values().all(|x|*x==0))
}
fn price(g:&Game,d:&Lab,c:&Choice,verify:bool,check:&mut Checker)->(u64,u64){
    if c.den==0{return(c.cost,INF)}
    let(mut l,mut h,mut done)=(0u128,0u128,true);
    for &(y,w)in &c.law{
        let z=if verify{check.certify(g,d,y,d.log.len(),3)}else{d.lookup(y)};
        l+=(z.lo as u128)*w as u128;
        if z.hi==INF{done=false}else{h+=(z.hi as u128)*w as u128}
    }
    (c.cost+floor7(l,c.den),if done{c.cost+ceil7(h,c.den)}else{INF})
}
// Positive part of Q(b)-Q(a). Match complete public states, never fingerprints.
fn delta(d:&Lab,b:&Choice,a:&Choice,base:&HashMap<State,u64>)->(u64,u64,u64){
    if b.den==0||a.den==0||b.den>1000000000||a.den>1000000000{return(0,INF,0)}
    let den=i128::from(b.den)*i128::from(a.den);
    let mut lo=(b.cost as i128-a.cost as i128)*den;let mut hi=lo;
    let(mut low_ok,mut high_ok,mut same)=(true,true,0i128);
    let mut order=HashMap::<State,u64>::default();
    for &(y,w)in &a.law{order.insert(y,w);}
    let mut term=|s:State,bw:u64,aw:u64|{
        let p=bw as i128*a.den as i128;let q=aw as i128*b.den as i128;
        same+=p.min(q);
        let diff=p-q;
        if diff==0{return}
        let v=d.lookup(s);
        if diff<0{
            hi+=diff*v.lo as i128;
            if v.hi==INF{low_ok=false}else{lo+=diff*v.hi as i128}
        }else{
            lo+=diff*v.lo as i128;
            if v.hi==INF{high_ok=false}else{hi+=diff*v.hi as i128}
        }
    };
    for &(y,w)in &b.law{term(y,w,*order.get(&y).unwrap_or(&0))}
    for &(y,w)in &a.law{if !base.contains_key(&y){term(y,0,w)}}
    (if low_ok{(lo.max(0)/den)as u64}else{0},
     if high_ok{((hi.max(0)+den-1)/den)as u64}else{INF},(same*1000000/den)as u64)
}
fn layer(g:&Game,d:&mut Lab,s:State,c:&[Choice],pick:usize,cap:u64,t:u8){
    let extra=cap.saturating_sub(d.used());
    let reservation=if t==0{extra/6}else{extra*38/100};
    d.sweep(g,s,t,d.used()+reservation);
    let left=cap.saturating_sub(d.used());
    if left==0{return}
    let cut=d.used()+left*36/100;
    let mut start=d.used();
    let others=(0..c.len()).filter(|&j|j!=pick).take(6);
    for (ix,k)in std::iter::once(pick).chain(others).enumerate(){
        let end=if ix==0{start+left*23/100}else{start+(cut-start)/(c.len().min(7)-ix)as u64};
        let v=&c[k];let mut remain=v.den;
        d.epoch+=1;
        for &(y,w)in &v.law{
            let available=end.saturating_sub(d.used());
            if available==0{break}
            d.stop=(d.used()+(available*w/remain).max(4)).min(end);
            remain-=w;
            d.expand(g,y,12+3*t,t);
        }
        start=d.used().min(cut)
    }
    d.deepen(g,s,14+3*t,t,cap);
}
pub(super)fn run(g:&Game,x:&mut Tokens){
    let s=read_state(x);assert!(!s.won()&&s.x[121]==0);
    let n:usize=num(x);let pick:usize=num(x);let width:usize=num(x);
    let verify=num::<u8>(x)>0;let steps:usize=num(x);let unique:usize=num(x);
    assert!(pick<n&&n<=512&&width<=6000&&steps<=12&&unique<=2000000);
    let mut options=vec![];
    for _ in 0..n{
        let word=num(x);let size=num(x);
        let a=unpack(g,s,word,size,false);
        if verify && a.den>0{equivalent(&a,&unpack(g,s,word,size,true))}
        options.push(a)
    }
    let b=&options[pick];
    let mut base=HashMap::<State,u64>::default();
    for &(y,w)in &b.law{base.insert(y,w);}
    let mut d=Lab{map:HashMap::default(),log:vec![UNKNOWN],m:Meter::default(),epoch:0,stop:0,width,unique};
    let mut check=Checker::default();
    for i in 0..steps{
        let cap:u64=num(x);let t:u8=num(x);assert!(t<=6&&cap<=10000000);
        let start=Instant::now();
        layer(g,&mut d,s,&options,pick,cap,t);
        let solve=start.elapsed().as_nanos();
        let at=Instant::now();
        check.marked.resize(d.log.len(),0);
        let r=if verify{check.certify(g,&d,s,d.log.len(),3)}else{d.lookup(s)};
        for (j,a)in options.iter().enumerate(){
            let (l,h)=price(g,&d,a,verify,&mut check);
            let (p,q,w)=if j==pick{(0,0,1000000)}else{delta(&d,b,a,&base)};
            println!("RC {i} {j} {} {} {} {l} {h} {p} {q} {w}",a.cost,a.den,a.law.len())
        }
        let m=&d.m;
        println!("RS {i} {cap} {t} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {}",
            r.lo,r.hi,r.a,m.nodes,m.hits,m.edges,m.rows,m.overflow,m.draws,m.ignored,m.blocked,d.map.len(),d.log.len(),d.used(),
            check.low,check.high,check.legal,check.events,check.arcs,solve,at.elapsed().as_nanos(),std::mem::size_of::<(State,Cell)>());
    }
}
