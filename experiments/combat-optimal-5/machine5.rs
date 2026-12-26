use std::fs::File;
type Tokens<'a>=std::str::SplitWhitespace<'a>;
fn num<T:std::str::FromStr>(input:&mut Tokens)->T{
    input.next().unwrap().parse().ok().unwrap()
}
fn read_state(input:&mut Tokens)->State{
    let mut s=State{h:num(input),b:num(input),r:num(input),x:[0;KEYS]};
    for x in &mut s.x{*x=num(input)}
    s
}
fn write_state(s:State)->String{
    let mut text=format!("{} {} {}",s.h,s.b,s.r);
    for x in s.x{text.push_str(&format!(" {x}"))}
    text
}
fn load_game(input:&mut Tokens)->Game{
    let mut game=Game{enemy:num(input),n:num(input),strikes:num(input),..Default::default()};
    if game.n>TYPES{game.razor=true;game.n-=TYPES}
    for j in 0..game.n{game.cards[j]=Card{kind:num(input),up:num(input),energy:num(input),hit:num(input),block:num(input),target:num(input)}}
    if game.razor{
        for j in 0..game.n{
            game.plus[j]=Card{kind:num(input),up:num(input),energy:num(input),hit:num(input),block:num(input),target:num(input)};
            game.bins[j]=num(input)
        }
    }
    game
}
fn witness_rows(p:&str,e:&mut Engine)->Result5<()>{
    let lines=io::BufReader::new(File::open(p).unwrap()).lines();
    for line in lines{
        let s=line.unwrap();let mut a=s.split_whitespace();let key=(read_state(&mut a),num(&mut a),num(&mut a));
        if e.witness.insert(key,num(&mut a)).is_some(){return Err("duplicate")}
        assert!(a.next().is_none())
    }
    Ok(())
}
fn query(data:&str)->Result5<String>{
    let started=Instant::now();let mut x=data.split_whitespace();
    let cmd=x.next().unwrap();let game=load_game(&mut x);let s=read_state(&mut x);
    if cmd=="floor"{return floor5(game,s,&mut x)}
    if cmd=="inspect"{return inspect5(game,s,&mut x)}
    let mut m1=[0;96];let mut m2=[0;96];
    let n=legal(&game,s,&mut m1);let q=auditor_menu(&game,s,&mut m2);
    m1[..n].sort();m2[..q].sort();assert_eq!(m1[..n],m2[..q]);
    if cmd=="menu"{return Ok(m1[..n].iter().map(|v|v.to_string()).collect::<Vec<_>>().join(" "))}
    if cmd=="step"{
        let a=num(&mut x);if !m1[..n].contains(&a){return Err("illegal")}
        let m=play(&game,s,a);let (d,mut opts)=branches(&game,m,false);
        let (d2,mut other)=branches(&game,m,true);
        opts.sort_by_key(|y|(y.0.x,y.0.h,y.0.r,y.0.b));other.sort_by_key(|y|(y.0.x,y.0.h,y.0.r,y.0.b));
        assert_eq!(d,d2);assert_eq!(opts,other);
        let mut v=format!("{} {} {} {} {}",m.cost,m.draw,u8::from(m.turn),d,opts.len());
        for (u,w) in opts{v.push_str(&format!(" {w} {}",write_state(u)))}
        return Ok(v)
    }
    assert_eq!(cmd,"solve");
    let mode:u8=num(&mut x);let t:u8=num(&mut x);let rolls:u8=num(&mut x);
    let deal_unit:u128=num(&mut x);let roll_unit:u128=num(&mut x);let limit=num(&mut x);let cap=num(&mut x);
    let open:u8=num(&mut x);let file=x.next().unwrap();
    let mut base=unit_one().mul(if mode==3{1000}else{1});
    let mut unit=vec![vec![base]];
    for _ in 0..t{
        base=base.wide(deal_unit);
        let mut v=vec![base];for _ in 0..rolls{base=base.wide(roll_unit);v.push(base)}
        unit.push(v);
    }
    base.mul(1000000);
    let mut engine=Engine{game,mode,rolls,deal_unit,roll_unit,unit,nodes:0,limit,cap,lookups:0,edges:0,leaves:0,
        table:HashMap::default(),bags:HashMap::default(),witness:HashMap::default(),used:HashMap::default()};
    if mode==2{witness_rows(file,&mut engine)?}
    let mut start=Move::new(s);start.turn=true;start.draw=5;
    let (answer,chosen)=if open!=0{
        assert_eq!(s.h,0);
        base=base.wide(deal_unit);
        (engine.integrate(start,t,rolls)?,255)
    }else{engine.pick(s,t,rolls)?};
    let solved=started.elapsed().as_nanos();
    if mode==2&&engine.used.len()!=engine.witness.len(){return Err("extra")}
    let nodes=engine.nodes;let edges=engine.edges;let leaves=engine.leaves;
    if mode==0&&file!="-"&&answer.up!=INF{
        if open!=0{
            for (u,_) in branches(&engine.game,start,false).1{engine.collect(u,t,rolls)?}
        }else{engine.collect(s,t,rolls)?}
        let mut sorted=Vec::with_capacity(engine.witness.len());
        for (&(s,t,r),a)in &engine.witness{sorted.push(format!("{} {t} {r} {a}",write_state(s)))}
        sorted.sort_unstable();
        let mut out=io::BufWriter::new(File::create_new(file).unwrap());
        for row in sorted{writeln!(out,"{row}").unwrap()}
        out.flush().unwrap()
    }
    Ok(format!("{} {} {} {} {} {} {} {} {} {} {} {} {} {}",
        answer.lo.text(),answer.up.text(),base.text(),chosen,nodes,edges,leaves,engine.table.len(),engine.lookups,engine.bags.len(),engine.witness.len(),solved,engine.nodes,started.elapsed().as_nanos()))
}
fn main(){
    for line in io::stdin().lock().lines(){
        match query(&line.unwrap()){Ok(text)=>println!("{text}"),Err(e)=>println!("stop {e}")}
        io::stdout().flush().unwrap()
    }
}
