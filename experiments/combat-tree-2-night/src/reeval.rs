// Evaluation-only reader for an arbitrary *precommitted* public menu.
// The planner sees no external ticket, evaluation or sibling price.
// A continuation can be shared only at identical complete public states
// with the same controller, initial context and rule/model versions.
fn reeval(g:&Game,initial:State,net:&Net,x:&mut Tokens){
    let cfg=Config2::read(x);
    let s=read_state(x);
    let k:usize=num(x);
    let mut menu=Vec::new();
    let mut fast=setup(g,initial,net,true);
    assert!(!physical(g,&s)&&k>0&&k<128);
    for j in 0..k{
        let path:u128=num(x);let len:u8=num(x);
        assert!(len>0 && len<=16);
        let (m,c)=advance(g,s,&path.to_le_bytes()[..len as usize],true);
        let f=Front{m,path,len,spent:c as u32,turns:m.turn as u8,carry:()};
        verify_slate(g,s,f);
        let z=fast.price(f);
        println!("A {j} {c} {z} {} {} {} {} {}",m.draw,m.turn as u8,m.state.won()as u8,code10(m.state),write_state(m.state));
        menu.push(f)
    }
    let n:usize=num(x);
    let flags:usize=num(x);
    let mut work=Work::default();
    let mut cache=HashMap::<State,Front>::default();
    let mut hits=0u64;let mut fresh=0u64;
    for i in 0..n{
        let salt:u64=num(x);
        for (j,&f)in menu.iter().enumerate(){
            for style in 0..=1{
                if (flags & (1<<style))==0{continue}
                let mut rng=stream(0,salt,0);
                let mut u=draw(g,f.m,&mut work,&mut rng);
                let mut paid=i64::from(f.spent);
                let mut ok=false;
                let mut cnt=1;
                for _ in 1..96{
                    if u.won(){ok=true;break}
                    if telegraph(g,&u).0>170{break}
                    let a=if style==0{
                        let Some(a)=fast.default(u)else{break};a
                    }else if let Some(&a)=cache.get(&u){hits+=1;a}
                    else{
                        let mut q=Search2::new(g,u,net,cfg);
                        q.branch2();
                        let a=q.commit();
                        fresh+=1;
                        if cache.len()<24_000{cache.insert(u,a);}
                        a
                    };
                    if flags&4!=0&&i==0{
                        println!("E {j} {style} {cnt} {} {} {} {}",code10(u),a.path,a.len,a.spent)
                    }
                    paid+=i64::from(a.spent);
                    cnt+=1;
                    u=draw(g,a.m,&mut work,&mut rng);
                }
                if !ok&&!u.won(){paid=-1;}
                println!("Y {i} {j} {style} {paid} {cnt} {}",code10(u));
            }
        }
    }
    println!("Y2 {hits} {fresh}");
}
