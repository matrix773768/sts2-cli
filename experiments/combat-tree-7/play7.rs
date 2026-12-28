fn line7(step:usize,turn:usize,s:State,u:&Action7,final_code:u64){
    println!("T {step} {} {} {} {} {} {} {turn} {} {} {} {} {} {} {} {} {final_code} {}",
        u.path,u.len,u.c,u.src,u.idx,u.n,u.m.turn as u8,u.m.draw,u.m.state.x[FORK],u.nodes,u.ns,
        u.m.cost,code10(s),code10(u.m.state),u.m.state.won()as u8)
}
fn game7(g:&Game,s0:State,net:&Net,x:&mut Tokens){
    let cfg=Config2::read(x);let mut run=Run7::read(g,s0,x);
    let mut rng=stream(0,num(x),0);let log:u8=num(x);let single:u8=num(x);
    let mut s=if single!=0{read_state(x)}else{s0};
    if single!=0{run.core.turn=num(x)}
    let mut fees=0;let mut doses=0;let mut w=Work::default();
    for step in 0..128{
        if s.won()||telegraph(g,&s).0>170{break}
        let turn=run.core.turn;let z=run.pick(s,u32::MAX,net,cfg,step,log);
        if single!=0{line7(step,turn,s,&z,0);break}
        fees+=z.c;doses+=z.path.to_le_bytes()[..z.len as usize].iter().map(|&a|u32::from(consumed7(a))).sum::<u32>();
        let next=draw(g,z.m,&mut w,&mut rng);
        line7(step,turn,s,&z,code10(next));s=next;
    }
    println!("B {fees} {} {} {doses}",s.won()as u8,code10(s))
}
fn native7(g:&Game,s0:State,net:&Net,x:&mut Tokens,opt:&mut Option<Run7>){
    let cfg=Config2::read(x);let j:usize=num(x);
    if j==0{*opt=Some(Run7::read(g,s0,x))}
    let run=opt.as_mut().unwrap();
    assert!(run.core.agrees(g,s0));
    let hp:u32=num(x);let s=read_state(x);let turn=run.core.turn;
    let a=run.pick(s,hp,net,cfg,j,0);
    line7(j,turn,s,&a,0)
}
