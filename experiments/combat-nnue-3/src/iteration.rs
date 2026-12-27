// One command owns one initial context, one immutable policy and one action
// cache. No price or random outcome is ever cached across commands.
fn teacher(p:&mut Propose, s:State, net:&Net, student:bool)->Option<Front>{
    if !student{return cheap10(p,s)}
    let a=inventory(p,s,11,180)?;
    if a.len()==1 || forced_only(&s){return Some(a[0])}
    a.into_iter().min_by_key(|&f| i64::from(f.spent)*1000+
        if f.m.state.won(){0}else{net.bill(p.game,f)})
}
thread_local! {
    static REPORT:std::cell::Cell<bool>=const{std::cell::Cell::new(false)};
    static LONG:std::cell::Cell<usize>=const{std::cell::Cell::new(0)};
}
fn witness(s:State,f:Front,total:i64){
    if REPORT.get(){println!("W {} {} {} {} {total} {}",code10(s),f.path,f.len,f.spent,write_state(s))}
}
// Independently account the first fee in the T path and the suffix alone
// in this path. A failure is a masked label, never a numerical target.
fn suffix(t:&mut Data10, f:Front, idx:u64, salt:u64)->Option<i64>{
    let mut r=stream(idx,salt,12);
    let mut s=draw(t.p.game,f.m,&mut t.p.w,&mut r);
    let mut paid=0;
    for step in 0..96 {
        if s.won(){return Some(paid)}
        if step==64 {LONG.set(LONG.get()+1)}
        if telegraph(t.p.game,&s).0>170{return None}
        let a=t.default(s)?;
        witness(s,a,paid+i64::from(f.spent));
        paid+=i64::from(a.spent);
        s=draw(t.p.game,a.m,&mut t.p.w,&mut r);
    }
    s.won().then_some(paid)
}
fn setup<'a>(g:&'a Game,s:State,net:&'a Net,student:bool)->Data10<'a>{
    let mut c=settings();
    if student{c.eval=9}
    Data10::new(g,s,net,c)
}
fn investigate(g:&Game,initial:State,net:&Net,x:&mut Tokens){
    let s=read_state(x);
    let mode=x.next().unwrap();
    let student=num::<u8>(x)!=0;
    let n:u64=num(x);
    let salt:u64=num(x);
    let mask:u32=num(x);
    let mut t=setup(g,initial,net,student);
    let menu=inventory(&mut t.p,s,11,180).unwrap();
    checked(g,s,&menu);
    REPORT.set(mode.starts_with('w'));
    for (k,&f) in menu.iter().enumerate(){
        if mask>>k&1==0{continue}
        let mut values=Vec::new();
        for i in 0..n{
            let v=match mode {
                "suffix"|"ws"=>suffix(&mut t,f,i,salt).map(|v|v+i64::from(f.spent)),
                "cost"|"wc"=>{let before=t.stats.cuts;
                    let v=t.cost(f,0,i,salt,false);(t.stats.cuts==before).then_some(v/1000)},
                "price"|"wp"=>t.proceed(f,0,i,salt,false).map(|v|v/1000),
                _=>panic!()
            };
            values.push(v.unwrap_or(-1));
        }
        print!("Q {k} {} {} {} {}",f.path,f.len,f.spent,t.price(f));
        for y in values {print!(" {y}")}
        println!()
    }
    REPORT.set(false);
}
fn flight(g:&Game,s:State,net:&Net,x:&mut Tokens,mut out:Option<&mut impl Write>,build:bool){
    let salt:u64=num(x);
    let role:u8=num(x);
    let phases:usize=num(x);
    let n:u64=num(x);
    let mut rng=stream(0,salt,0);
    let mut explore=stream(0,salt^0x8355c62a,0);
    let mut t=setup(g,s,net,role==1);
    let mut state=s;
    LONG.set(0);
    for step in 0..phases{
        if build && (state.won()||telegraph(g,&state).0>170){break}
        let menu=inventory(&mut t.p,state,11,180).unwrap();
        let m=menu.len();
        let auto=m>1 && !forced_only(&state);
        let (chosen,salt)=if build{
            checked(g,state,&menu);
            let parent=if auto{menu.iter().enumerate().min_by_key(|(_,f)|t.price(**f)).unwrap().0}else{0};
            let ix=if role==1{parent}else if role==2 && step<3 && auto{explore.below(m as u64) as usize}else{0};
            (ix,parent as u64)
        }else{(num::<usize>(x),num::<u64>(x))};
        let a=menu[chosen];
        println!("M {step} {} {m} {chosen} {} {} {} {} {} {} {salt}",code10(state),a.path,a.len,a.spent,a.m.draw,a.m.turn as u8,auto as u8);
        let parent=parent_features(g,state);
        for (k,&f) in menu.iter().enumerate(){
            let win=f.m.state.won();
            print!("F {step} {k} {} {} {} {} {}",f.path,f.len,f.spent,code10(f.m.state),win as u8);
            if auto && !win{
                if build {
                    let feat=feature(g,f);
                    let w=out.as_deref_mut().unwrap();
                    for v in parent[341..].iter().chain(&feat){w.write_all(&v.to_le_bytes()).unwrap();}
                }else{
                    for i in 0..n{
                        let v=suffix(&mut t,f,i,salt).unwrap_or(-1);
                        print!(" {v}");
                    }
                }
            }
            println!()
        }
        state=draw(g,a.m,&mut t.p.w,&mut rng);
    }
    if let Some(w)=out{w.flush().unwrap();}
    println!("E {} {} {}",state.won() as u8,code10(state),LONG.get());
}
fn benchmark(g:&Game,initial:State,net:&Net,x:&mut Tokens){
    let s=read_state(x);
    let times=num::<usize>(x);
    let mut t=Data10::new(g,initial,net,settings());
    let menu=inventory(&mut t.p,s,11,180).unwrap();
    let at=Instant::now();
    let mut total=0;
    for _ in 0..times{
        for &f in &menu {total+=std::hint::black_box(t.price(std::hint::black_box(f)))}
    }
    println!("P {} {} {} {} {total}",at.elapsed().as_nanos(),t.stats.net_calls,t.stats.net_ns,menu.len());
}
fn cross(g:&Game,initial:State,net:&Net,x:&mut Tokens){
    let s=read_state(x);
    let n:u64=num(x);
    let mut a=setup(g,initial,net,false);
    let mut b=setup(g,initial,net,true);
    let menu=inventory(&mut a.p,s,11,180).unwrap();
    checked(g,s,&menu);
    for (k,&f) in menu.iter().enumerate(){
        let v:i64=(0..n).map(|i|a.cost(f,0,i,settings().salt,false)).sum();
        let u:i64=(0..n).map(|i|b.cost(f,0,i,settings().salt,false)).sum();
        println!("X {k} {} {} {} {} {} {} {} {v} {u}",f.path,f.len,f.spent,f.m.draw,f.m.turn as u8,f.m.state.won() as u8,a.price(f));
    }
    println!("C {} {} {}",a.stats.cuts,b.stats.cuts,forced_only(&s) as u8);
}
