fn cfg5(fuel:u64)->Config2{Config2{mode:40,por:3,leaf:0,depth:7,groups:4,fuel:fuel*1000,extra:0,safety:60000,flags:0}}
// First upcoming free decision uses the frozen tree. Execute that commitment,
// then hand back to the same G1 policy. The depth is counted in decisions.
fn deeper5(g:&Game,net:&Net,t:&mut Data10,f:Front,i:u64,salt:u64,
        cache:&mut HashMap<State,Front>,fuel:u64,changed:&mut usize)->Option<i64>{
    let mut r=stream(i,salt,12);
    let mut s=draw(g,f.m,&mut t.p.w,&mut r);
    let mut paid=0;let mut free=true;
    for _ in 0..96{
        if s.won(){return Some(paid)}
        if telegraph(g,&s).0>170{return None}
        let mut a=t.default(s)?;
        if free&&!forced_only(&s){
            free=false;
            let b=if let Some(&v)=cache.get(&s){v}else{
                let mut h=Search2::new(g,s,net,cfg5(fuel));
                h.branch2();
                // 1 is a normal fuel stop: execute the last completed root price.
                if h.z.miss>1{return None}
                let v=h.commit();
                if cache.len()<6000{cache.insert(s,v);}
                v
            };
            *changed+=different(a,b)as usize;a=b;
        }
        paid+=i64::from(a.spent);
        s=draw(g,a.m,&mut t.p.w,&mut r)
    }
    s.won().then_some(paid)
}
fn all5(g:&Game,p:&mut Propose,s:State)->Option<Vec<Front>>{
    let a=inventory(p,s,11,180)?;
    Some(slate(g,s,a,&mut PorStats::default()))
}
fn teach5(g:&Game,initial:State,net:&Net,x:&mut Tokens){
    let travel=num(x);let choose=num(x);let salt:u64=num(x);
    let count:u64=num(x);let cap:usize=num(x);let phases:usize=num(x);
    let fuel:u64=num(x);let fixed:u8=num(x);
    let mut s=if fixed==0{initial}else{read_state(x)};
    let mut t=setup(g,initial,net,true);
    let mut ar=stream(0,travel,0);let mut pr=stream(0,choose,0);
    let mut memo=HashMap::default();let mut changes=0;
    for j in 0..phases{
        if s.won()||telegraph(g,&s).0>170{break}
        let Some(a)=all5(g,&mut t.p,s)else{println!("X {j}");break};
        let m=a.len();
        let mut order:Vec<_>=(0..m).collect();
        if cap<m{
            for k in 1..cap{let n=k+pr.below((m-k)as u64)as usize;order.swap(k,n)}
            order.truncate(cap);
        }
        let local=salt.wrapping_add((j as u64).wrapping_mul(0x9e3779b97f4a7c15));
        let visit=if pr.below(3)>0{a.iter().enumerate().min_by_key(|(_,f)|t.price(**f)).unwrap().0}else{pr.below(m as u64)as usize};
        println!("H {j} {m} {visit} {local} {} {} {}",a[visit].path,a[visit].len,write_state(s));
        if m>1 && !forced_only(&s){
            for &k in &order{
                let f=a[k];assert!(f.len>0);verify_slate(g,s,f);
                let price=t.price(f);
                let done=f.m.state.won();
                let mut totals=Vec::new();
                for i in 0..count{
                    let u=if done{Some(0)}else if fuel==0{suffix(&mut t,f,i,local)}
                      else{deeper5(g,net,&mut t,f,i,local,&mut memo,fuel,&mut changes)};
                    totals.push(u.unwrap_or(-1));
                }
                print!("A {k} {} {} {} {price} {} {} {} {} {} {} {}",
                   f.path,f.len,f.spent,done as u8,f.m.draw,f.m.after,f.m.turn as u8,f.m.intents,f.m.incoming,code10(f.m.state));
                for y in totals{print!(" {y}")}println!();
            }
        }
        if j+1==phases{break}
        s=draw(g,boundary(g,s,a[visit]).m,&mut t.p.w,&mut ar);
    }
    println!("F {changes} {} {}",memo.len(),t.cheap.len())
}
