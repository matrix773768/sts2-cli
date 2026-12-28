// Evaluation-only. Build a public root in isolation, then reveal fresh test
// conditions. A table caches *identical* public decisions across paired test
// repetitions. This is never used to measure latency or to alter a menu.
#[derive(Clone,Copy)]
struct Reply2{f:Front,value:i64,j:usize,m:usize,fail:usize}
fn reply(q:&Search2)->Reply2{
    let root=&q.nodes[0];
    Reply2{f:q.commit(),value:scaled_t(root.price()),j:root.win,m:root.acts.len(),fail:q.z.abort}
}
fn planned(q:&Search2,pair:(usize,usize),s:State)->(usize,usize,Option<Front>,i64,i64){
    // Perform full state equality, not merely code equality. When a law
    // spans multiple forced actions, keep the same owner until observed.
    let (i,j)=pair;
    let off=(NIL,0,None,-1,0);
    if i==NIL{return off}
    let a=&q.nodes[i].acts[j];
    if !a.open(){return off}
    if let Some(id)=q.key.probe(&s,&q.states){
        let v=&q.states[id];
        if v.next!=NIL{return (i,j,Some(q.through[v.next]),-2,0)}
        for y in &a.kids{
            if y.law.id!=id{continue}
            let p=pico(y.law.p);
            if y.link==NIL{return(NIL,0,None,scaled_t(y.init),p)}
            let next=&q.nodes[y.link];
            let move_=&next.acts[next.win];
            return (y.link,next.win,Some(move_.f),scaled_t(move_.v),p)
        }
    }
    off
}
fn follow(g:&Game,s0:State,net:&Net,x:&mut Tokens){
    // Mode 0: committed prefix followed by tail cfg.
    // 1: full first script. 2: root contingent plan until unpriced.
    // 3: committed prefix and G1. 4: fixed candidate script and G1.
    let cfg=Config2::read(x);
    let tail=Config2::read(x);
    let mode:u8=num(x);
    let fixed:usize=num(x);
    let n:usize=num(x);
    let dump:usize=num(x);
    assert!(mode<=4 && n>0 && !physical(g,&s0));
    let mut q=Search2::new(g,s0,net,cfg);
    q.branch2();
    let a=reply(&q);
    let j=if mode==4{fixed}else{a.j};
    let plan=&q.nodes[0].acts[j];
    let top=if matches!(mode,1|2|4){plan.f}else{a.f};
    verify_slate(g,s0,top);
    println!("A {j} {} {} {} {} {} {} {}",a.m,top.path,top.len,top.spent,scaled_t(plan.v),plan.f.path,plan.f.len);
    let mut saved=HashMap::<State,Reply2>::default();
    let mut cheap=setup(g,s0,net,true);
    let mut work=Work::default();
    for k in 0..n{
        let salt:u64=num(x);
        let mut u=stream(0,salt,0);
        let mut s=s0;
        let mut paid=0u64;
        let mut same=(0,j);
        let mut stops=0;
        for tick in 0..96{
            if s.won()||telegraph(g,&s).0>170{break}
            let start=Instant::now();
            let (i,j2,offer,before,p)=if tick==0{(0,j,Some(plan.f),scaled_t(plan.v),1_000_000_000_000)}
                else{planned(&q,same,s)};
            let out=if tick==0{Reply2{f:top,j,..a}}
                else if mode==2 && offer.is_some(){Reply2{f:offer.unwrap(),value:before,j:j2,m:0,fail:0}}
                else if let Some(r)=saved.get(&s){*r}
                else{
                    let r=if mode>=3{
                        let f=cheap.default(s).expect("student");
                        Reply2{f,value:-1,j:0,m:0,fail:0}
                    }else{
                        let mut b=Search2::new(g,s,net,tail);
                        b.branch2();reply(&b)
                    };
                    if saved.len()<4096{saved.insert(s,r);}
                    r
                };
            let f=out.f;
            let (word,len,linked,identical)=if let Some(b)=offer{(b.path,b.len,
                b.m==f.m&&b.spent==f.spent,b.path==f.path&&b.len==f.len)}else{(0,0,false,false)};
            same=if linked{(i,j2)}else{(NIL,0)};
            paid+=f.spent as u64;
            let z=draw(g,f.m,&mut work,&mut u);
            if k<dump{
                verify_slate(g,s,f);
                println!("E {k} {tick} {} {} {} {} {} {} {} {} {word} {len} {before} {p} {} {} {} {} {} {}",
                     code10(s),out.j,out.m,f.path,f.len,f.spent,out.value,out.fail,linked as u8,identical as u8,
                     code10(z),u.2,start.elapsed().as_nanos(),if i==NIL{-1}else{i as i64});
                if dump>n{println!("P {k} {tick} {}",write_state(s))}
            }
            stops+=1;s=z;
        }
        println!("B {k} {paid} {} {} {stops}",s.won()as u8,code10(s));
    }
}
