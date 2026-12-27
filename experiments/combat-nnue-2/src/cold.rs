// Independent reader: observed training path from recorded legal words, reference
// price by SOLVE-10 Data10.proceed, not lesson/suffix. Recreate common shifts.
fn attest(g:&Game,initial:State,net:&Net,x:&mut Tokens) {
    let mut t=Data10::new(g,initial,net,settings());
    let salt:u64=num(x);
    let id:usize=num(x);
    let mut r=stream(0,salt,0);
    let mut s=initial;
    for phase in 0..num::<usize>(x) {
        let j:usize=num(x);
        let ticket:u64=num(x);
        let word:u128=num(x);
        let n:usize=num(x);
        let m=inventory(&mut t.p,s,11,180).unwrap();
        checked(g,s,&m);
        let pick=if id%3==0 || phase>3 || m.len()==1 {0} else {r.below(m.len() as u64) as usize};
        assert_eq!(j,pick);
        assert_eq!((word,n),(m[j].path,m[j].len as usize));
        let (v,c)=advance(g,s,&word.to_le_bytes()[..n],true);
        println!("M {phase} {} {c}",m.len());
        for _ in 0..num::<usize>(x){
            let k:usize=num(x);
            let count:u64=num(x);
            let f=m[k];
            assert!(!f.m.state.won());
            let mut total=0;
            for i in 0..count{
                total+=t.proceed(f,0,i,ticket,false).unwrap()/1000-f.spent as i64;
            }
            let values=feature(g,f);
            print!("F {phase} {k} {} {total} {} {} {}",f.spent,net.bill(g,f),f.m.draw,f.m.turn as u8);
            for value in values{print!(" {}",value.to_bits());}
            println!();
        }
        s=draw(g,v,&mut t.p.w,&mut r)
    }
}
