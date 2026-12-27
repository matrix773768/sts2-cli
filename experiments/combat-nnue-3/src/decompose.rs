// Post-hoc accounting only. No choices are sent back to a live policy.
// Before and after a fixed child action use the identical remaining public
// simulation tape. The chooser receives the state and opening, never the tape.
fn remaining(g:&Game,net:&Net,mut s:State,mut tape:Stream,first:Option<Front>)->Option<i64>{
    let mut total=0;
    let mut p=Propose::new(g,s);
    for step in 0..96{
        if s.won(){return Some(total)}
        if telegraph(g,&s).0>170{return None}
        let f=if step==0 && first.is_some(){first.unwrap()}else{
            let m=inventory(&mut p,s,11,180)?;
            m[cold_choice(g,net,&m)]
        };
        let (event,paid)=advance(g,s,&path9(f),true);
        total+=paid as i64;
        s=draw(g,event,&mut p.w,&mut tape);
    }
    s.won().then_some(total)
}
fn decompose(g:&Game,initial:State,net:&Net,x:&mut Tokens){
    let mut tape=stream(0,num(x),0);
    let mut s=initial;
    let mut p=Propose::new(g,s);
    let mut total=0;
    for pos in 0..num::<usize>(x){
        let menu=inventory(&mut p,s,11,180).unwrap();
        let i=cold_choice(g,net,&menu);
        let j:usize=num(x);
        let child=menu[j];
        if i!=j{
            let before=remaining(g,net,s,Stream(tape.0,tape.1,tape.2),None);
            let after=remaining(g,net,s,Stream(tape.0,tape.1,tape.2),Some(child));
            println!("V {pos} {i} {j} {total} {} {}",before.unwrap_or(-1),after.unwrap_or(-1));
        }
        let (m,c)=advance(g,s,&path9(child),true);
        s=draw(g,m,&mut p.w,&mut tape);
        total+=c;
    }
    println!("B {total} {} {}",s.won() as u8,code10(s));
}
