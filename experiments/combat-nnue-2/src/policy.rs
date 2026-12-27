// Only the current public game, state, fixed network and a constant protocol
// enter selection. Outer stream, donor and previous arms are never passed.
fn settings()->Params{
    Params{model:2,k:3,add:5,open:6,cap:400,ask:4,n:24,d:2,width:3,inner:4,eval:1,salt:0x625207}
}
fn pick(g:&Game,s:State,net:&Net,arm:&str,width:usize,n:u64,audit:bool)->(Front,bool){
    let at=Instant::now();
    let mut c=settings();
    if arm=="T1"{c.eval=0}
    if arm=="wide"{c.inner=6}
    let mut z=Data10::new(g,s,net,c);
    let menu=inventory(&mut z.p,s,width-1,180).expect("menu");
    let m=menu.len();
    let auto=m>1 && !forced_only(&s);
    let prep=at.elapsed().as_nanos();
    let trunc=z.p.w.trunc;
    let prop=z.p.w.edges;
    if audit{checked(g,s,&menu);}
    let mut chosen=0;
    let mut selected=vec![0];
    let mut costs=vec![-1i64;m];
    let mut sieve=vec![-1i64;m];
    let mut screening=0;
    let mut reps=1;
    let start=Instant::now();
    if auto && arm!="mu" {
        let recursive=matches!(arm,"E2"|"G4"|"T4"|"wide"|"T1");
        let screened=matches!(arm,"G4"|"T4"|"wide");
        let teachers=matches!(arm,"T4"|"T");
        assert!(recursive || teachers || arm=="G");
        selected=(0..m).collect();
        if screened || !recursive{
            for (j,&f) in menu.iter().enumerate(){
                sieve[j]=if teachers{
                    (0..n).map(|i|z.cost(f,0,i,c.salt,false)).sum()
                }else{z.price(f)};
            }
            if screened{
                selected.sort_by_key(|&j|(sieve[j],j));
                selected.truncate(4);
                selected.sort_unstable();
                screening=start.elapsed().as_nanos();
            }else{
                if teachers{reps=n}
                costs.clone_from(&sieve);
            }
        }
        if recursive{
            reps=n;
            for &j in &selected{
                costs[j]=(0..n).map(|i|z.cost(menu[j],if arm=="T1"{1}else{2},i,c.salt,arm!="T1")).sum();
            }
        }
        // A cut invalidates the comparison. Never optimize a penalty or a
        // subset of completed tickets. Sustain the fixed action and flag it.
        if z.stats.cuts==0{
            chosen=*selected.iter().min_by_key(|&&j|(costs[j],j)).unwrap();
        }else{
            costs.fill(-1);
        }
    }
    let score=start.elapsed().as_nanos();
    let f=menu[chosen];
    let b=menu[0];
    if audit{
        for (j,h) in menu.iter().enumerate(){
            println!("A {j} {} {} {} {} {} {} {} {} {} {} {} {}",
                h.path,h.len,h.spent,h.m.draw,u8::from(h.m.turn),h.m.state.x[FORK],h.m.state.x[CHOICE],
                h.m.intents,code10(h.m.state),u8::from(h.m.state.won()),sieve[j],costs[j]);
        }
    }
    let fields=[code10(s) as u128,m as u128,chosen as u128,f.path,f.len as u128,f.spent as u128,
        f.m.draw as u128,f.m.turn as u128,b.path,b.len as u128,b.spent as u128,b.m.draw as u128,
        b.m.turn as u128,auto as u128,reps as u128,(costs[0]+1) as u128,(costs[chosen]+1) as u128,
        prep,trunc as u128,prop as u128,screening,score,z.stats.net_calls as u128,z.stats.net_ns,
        z.stats.trials as u128,z.stats.decisions as u128,z.p.w.edges as u128,z.p.w.hits as u128,
        z.p.w.reused as u128,z.cheap.len() as u128,z.plan.len() as u128,selected.len() as u128,
        z.p.w.trunc as u128, z.stats.walks as u128,z.stats.cuts as u128];
    let mut msg=String::from("D");
    use std::fmt::Write as _;
    for field in fields{write!(&mut msg," {field}").unwrap();}
    println!("{msg}");
    (f,auto)
}
fn game(g:&Game,mut s:State,net:&Net,arm:&str,width:usize,n:u64,salt:u64,audit:bool){
    let mut outer=stream(0,salt,0);
    let mut paid=0;
    let mut had=false;
    let mut w=Work::default();
    for _ in 0..96{
        if s.won(){break}
        if telegraph(g,&s).0>170{break}
        let mode=if arm=="once"{if had{"mu"}else{"G"}}else{arm};
        let (a,free)=pick(g,s,net,mode,width,n,audit);
        had|=free;
        paid+=a.spent;
        s=draw(g,a.m,&mut w,&mut outer);
    }
    println!("B {paid} {} {}",s.won() as u8,code10(s));
}
// Reprice all proposals or a single disagreement on a disjoint random shift.
fn recheck(g:&Game,s:State,net:&Net,width:usize,n:u64,salt:u64,j:usize){
    let mut t=Data10::new(g,s,net,settings());
    let menu=inventory(&mut t.p,s,width-1,180).unwrap();
    checked(g,s,&menu);
    for (k,&f) in menu.iter().enumerate(){
        if j!=999 && k!=0 && k!=j{continue;}
        let mut v=Vec::new();
        for i in 0..n{
            v.push(t.proceed(f,0,i,salt,false).map_or(-1,|y|y/1000))
        }
        print!("Q {k} {} {} {} {}",f.path,f.len,f.spent,t.price(f));
        for y in v {print!(" {y}")}
        println!()
    }
}
