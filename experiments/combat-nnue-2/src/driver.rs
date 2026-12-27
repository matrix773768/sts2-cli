pub(super) fn execute(){
    let args:Vec<_>=std::env::args().collect();
    let mut file=if args.len()>2{
        Some(io::BufWriter::new(std::fs::File::create_new(&args[2]).unwrap()))
    }else{None};
    let mut head=Head::load(&args[1],b'P');
    ENHANCED.set(&std::fs::read(&args[1]).unwrap()[..3]==b"NN2");
    assert!(file.is_none()||!ENHANCED.get());
    let mut ctx=None;
    for line in io::stdin().lock().lines(){
        let text=line.unwrap();
        let mut x=text.split_whitespace();
        let cmd=x.next().unwrap();
        let at=Instant::now();
        let g=load_game(&mut x);
        g.check_table(SCHEMA).unwrap();
        let initial=read_state(&mut x);
        assert_eq!(initial.x[121],0);
        if cmd!="again"{
            let mut a=[0.;357];
            a[..40].copy_from_slice(&begin(&g,&initial));
            ctx=Some(head.context(&a));
        }
        let net=Net{head,ctx:ctx.take().unwrap(),check:false,prune:true,legacy:None};
        match cmd{
            "train"=>lesson(&g,initial,&mut x,file.as_mut().unwrap()),
            "battle"|"verify"=>{
                let arm=x.next().unwrap();
                game(&g,initial,&net,arm,num(&mut x),num(&mut x),num(&mut x),cmd=="verify")
            },
            "act"|"again"|"menu"=>{
                let s=if cmd=="menu"{read_state(&mut x)}else{initial};
                pick(&g,s,&net,x.next().unwrap(),num(&mut x),num(&mut x),cmd=="menu");
            },
            "price"=>{
                let s=read_state(&mut x);
                recheck(&g,s,&net,num(&mut x),num(&mut x),num(&mut x),num(&mut x))
            },
            "trace"=>{
                let mut s=initial;
                let mut rng=stream(0,num(&mut x),0);
                let mut w=Work::default();
                while let Some(path)=x.next(){
                    println!("S {}",write_state(s));
                    let word:u128=path.parse().unwrap();
                    let n:usize=num(&mut x);
                    let (m,c)=advance(&g,s,&word.to_le_bytes()[..n],true);
                    println!("C {c} {}",code10(m.state));
                    s=draw(&g,m,&mut w,&mut rng);
                }
                println!("B {} {}",s.won() as u8,code10(s));
            },
            _=>panic!("protocol")
        }
        assert!(x.next().is_none());
        ctx=Some(net.ctx);
        head=net.head;
        println!("Z {}",at.elapsed().as_nanos());
        io::stdout().flush().unwrap();
    }
}
