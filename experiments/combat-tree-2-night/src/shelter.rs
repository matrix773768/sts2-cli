// This service receives the revealed board *after* native execution.
    // Do not call it from search. Keep both denominators. Return only
    // matching zone triples, which still require a complete public match.
    if cmd == "shelter" {
        let a = num(&mut x);
        if !m1[..n].contains(&a) {return Err("illegal");}
        let hand:u128=num(&mut x);
        let bag:u128=num(&mut x);
        let discard:u128=num(&mut x);
        let m=play(&game,s,a);
        if m.cost!=0 || generation_mass(&m).is_some(){return Ok("full".into())}
        let (d,opts)=branches(&game,m,false);
        if opts.iter().any(|(z,_)|z.x[STAMPEDE]!=2){return Ok("full".into())}
        let mut incoming=0u64;
        let mut sent=0;
        let mut examined=0u64;
        let mut out=String::new();
        for (u,w) in opts{
            incoming=incoming.checked_add(w).expect("first");
            let (e,fee,more)=if u.x[CHOICE]==0 && !u.won() && u.x[120]>0{
                if legal(&game,u,&mut m1)!=1 || m1[0]!=0 ||
                    auditor_menu(&game,u,&mut m2)!=1 || m2[0]!=0{return Ok("full".into())}
                let r=play(&game,u,0);
                if generation_mass(&r).is_some(){return Ok("full".into())}
                let (dd,v)=branches(&game,r,false);
                (dd,r.cost,v)
            }else{(1,0,vec![(u,1)])};
            let mut mass=0u64;
            for (z,v) in more{
                mass=mass.checked_add(v).expect("second");
                examined+=1;
                if z.h!=hand || z.b!=bag || z.r!=discard {continue}
                out.push_str(&format!(" {w} {v} {e} {fee} {}",write_state(z)));
                sent+=1;
                if sent>12000{return Ok("full".into())}
            }
            assert_eq!(mass,e);
        }
        assert_eq!(incoming,d);
        return Ok(format!("{d} {examined} {sent}{out}"));
    }
