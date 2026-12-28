// External shifted execution after a legal path has been committed.
// No proposer, action scoring, menu optimization or learned evaluation.
fn postcommit(g:&Game,s:State,x:&mut Tokens){
    let n:usize=num(x);let mut path=Vec::with_capacity(n);
    for _ in 0..n{path.push(num::<u8>(x))}
    let (m,fee)=advance(g,s,&path,true);
    let fresh:usize=num(x);
    let bits:u64=num(x);
    let mut rng=if fresh==1{stream(0,bits,0)}else{Stream(bits,0,0)};
    let mut w=Work::default();
    let y=draw(g,m,&mut w,&mut rng);
    assert_eq!(rng.1,0);
    println!("STEP {} {} {} {} {} {} {} {}",code10(s),fee,code10(y),y.won()as u8,rng.0,m.draw,m.turn as u8,write_state(y))
}
