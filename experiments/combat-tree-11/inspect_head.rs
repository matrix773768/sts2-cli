    "sensitivity"=>{
        let s=read_state(&mut x);
        let act:u8=num(&mut x);
        let m=play(&g,s,act);
        if m.state.won(){
            println!("K 1");
        }else{
            let encode=|mm:Move| {
                let mem=seed_mem(&mm.state);
                let v=numeric(&g,mm,read_acc(&g,&mm.state,mem,false));
                let y=net.head.payment(&net.ctx,&v);
                (v,y)
            };
            let (v,y)=encode(m);
            let life=m.state.x[120];
            let mut low=m;
            low.state.x[120]=if life>1 {1} else {m.state.x[121]};
            let (u,l)=encode(low);
            let mut steam=m;
            if g.enemy==206 && m.state.x[381]>0{
                steam.state.x[381]=m.state.x[381].checked_add(3).unwrap();
            }
            let (w,b)=encode(steam);
            println!("A {} {} {} {} {} {} {} {} {} {} {} {} {} {}",
                m.state.x[12],m.state.x[0],life,low.state.x[120],m.state.x[381],steam.state.x[381],
                telegraph(&g,&m.state).0,telegraph(&g,&steam.state).0,
                y,l,b,(v!=u) as u8,(v!=w) as u8,m.turn as u8);
        }
    },
