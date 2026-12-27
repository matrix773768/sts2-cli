// Independent reader over the pinned NNUE-2 menu. Rebuild observed actions
// with the audit legal set and use an explicit fee loop, no Data10 rollout.
fn cold_choice(g:&Game,net:&Net,menu:&[Front])->usize {
    if menu.len()==1{return 0}
    let mut pick=0;
    let mut best=i64::MAX;
    for (j,&f) in menu.iter().enumerate(){
        let value=1000*i64::from(f.spent)+if f.m.state.won(){0}else{net.bill(g,f)};
        if value<best {best=value;pick=j;}
    }
    pick
}
fn independent(g:&Game,net:&Net,f:Front,salt:u64,i:u64,student:bool,
               cache:&mut HashMap<State,Front>,p:&mut Propose)->i64{
    let mut shift=stream(i,salt,12);
    let mut m=f.m;
    let mut cost=0;
    for turn in 0..=96{
        let state=draw(g,m,&mut p.w,&mut shift);
        if state.won(){return cost}
        if turn==96 || telegraph(g,&state).0>170{return -1}
        let a=if let Some(&a)=cache.get(&state){a}else{
            let Some(mm)=inventory(p,state,if student{11}else{0},180) else{return -1};
            let a=mm[cold_choice(g,net,&mm)];
            verify_word(g,state,a);
            if cache.len()<24000{cache.insert(state,a);}
            a
        };
        cost+=i64::from(a.spent);
        m=a.m;
    }
    unreachable!()
}
fn audit_bank(g:&Game,initial:State,net:&Net,x:&mut Tokens,file:Option<&mut std::io::BufReader<std::fs::File>>){
    use std::io::Read;
    let mut file=file;
    let check=file.is_some();
    let salt:u64=num(x);
    let mut rng=stream(0,salt,0);
    let mut seq=stream(0,salt^0x8355c62a,0);
    let role:usize=num(x);
    let n:u64=num(x);
    let mut state=initial;
    let mut p=Propose::new(g,initial);
    let mut cache=HashMap::default();
    for phase in 0..num::<usize>(x){
        let m=inventory(&mut p,state,11,180).unwrap();
        checked(g,state,&m);
        let free=m.len()>1 && !forced_only(&state);
        let chosen:usize=num(x);
        let ticket:u64=num(x);
        let parent=cold_choice(g,net,&m);
        if check{
            let idx=if role==1{parent}else if role==2 && phase<3 && free{seq.below(m.len() as u64) as usize}else{0};
            assert_eq!(chosen,idx);
        }
        println!("K {phase} {} {} {parent} {}",code10(state),m.len(),free as u8);
        let aux=parent_features(g,state);
        for (j,&f) in m.iter().enumerate(){
            let need=free && !f.m.state.won();
            let price=if need{net.bill(g,f)}else{0};
            print!("V {phase} {j} {} {} {} {} {} {price}",f.path,f.len,f.spent,code10(f.m.state),f.m.state.won() as u8);
            if need{
                if let Some(ref mut input)=file{
                    let mut buf=[0u8;373*4];
                    input.read_exact(&mut buf).unwrap();
                    let a=feature(g,f);
                    for (b,v) in buf.chunks_exact(4).zip(aux[341..].iter().chain(&a)){
                        assert_eq!(b,v.to_le_bytes());
                    }
                }else{
                    for i in 0..n{
                        let value=independent(g,net,f,ticket,i,role==1,&mut cache,&mut p);
                        print!(" {value}");
                    }
                }
            }
            println!()
        }
        let f=m[chosen];
        let (v,c)=advance(g,state,&path9(f),true);
        assert_eq!(c,u64::from(f.spent));
        state=draw(g,v,&mut p.w,&mut rng);
    }
    println!("E {} {}",state.won() as u8,code10(state));
}
fn replay_whole(g:&Game,initial:State,net:&Net,x:&mut Tokens){
    let mode=x.next().unwrap();
    let n:u64=num(x);
    let mut rng=stream(0,num(x),0);
    let mut state=initial;
    let mut p=Propose::new(g,initial);
    let mut total=0;
    for _ in 0..num::<usize>(x){
        let m=inventory(&mut p,state,11,180).unwrap();
        checked(g,state,&m);
        let idx:usize=num(x);
        let a=m[idx];
        let mut cuts=0;
        if mode=="G"{assert_eq!(idx,cold_choice(g,net,&m))}
        if mode=="mu"{assert_eq!(idx,0)}
        if matches!(mode,"T"|"TG") && m.len()>1{
            let mut cache=HashMap::default();
            let mut best=i64::MAX;
            let mut action=0;
            for (j,&f) in m.iter().enumerate(){
                let mut val=0;
                for i in 0..n{
                    let y=independent(g,net,f,0x625207,i,mode=="TG",&mut cache,&mut p);
                    cuts+=usize::from(y<0);
                    val+=y+i64::from(f.spent);
                }
                if val<best{best=val;action=j;}
            }
            assert_eq!(idx,if cuts==0{action}else{0});
        }
        let (v,c)=advance(g,state,&path9(a),true);
        println!("D {} {} {idx} {} {} {c} {} {} {} {} {} {cuts}",code10(state),m.len(),a.path,a.len,v.draw,v.turn as u8,m[0].path,m[0].len,m[0].spent);
        state=draw(g,v,&mut p.w,&mut rng);
        total+=c;
    }
    println!("B {total} {} {}",state.won() as u8,code10(state));
}
pub(super) fn execute(){
    let args:Vec<_>=std::env::args().collect();
    let mut file=args.get(2).map(|v|std::io::BufReader::new(std::fs::File::open(v).unwrap()));
    let mut head=Head::load(&args[1],b'P');
    ENHANCED.set(true);
    for line in io::stdin().lock().lines(){
        let text=line.unwrap();
        let mut x=text.split_whitespace();
        let cmd=x.next().unwrap();
        let g=load_game(&mut x);
        g.check_table(SCHEMA).unwrap();
        let initial=read_state(&mut x);
        assert_eq!(initial.x[121],0);
        let mut a=[0.;357];
        a[..40].copy_from_slice(&begin(&g,&initial));
        let ctx=head.context(&a);
        let net=Net{head,ctx,check:false,prune:false,legacy:None};
        match cmd{
            "bank"=>audit_bank(&g,initial,&net,&mut x,file.as_mut()),
            "check"=>replay_whole(&g,initial,&net,&mut x),
            _=>panic!("reader")
        }
        assert!(x.next().is_none());
        head=net.head;
        println!("Z 0");
        io::stdout().flush().unwrap();
    }
    if let Some(mut input)=file{
        use std::io::Read;
        assert_eq!(input.read(&mut [0]).unwrap(),0);
    }
}
