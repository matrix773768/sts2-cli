fn stress(edges:&[Edge])->Value{
    let mut w=edges[0].d.clone();
    let mut counts=[0u64;12];let mut example=Value::Null;
    for round in 0..3{
        for j in 0..edges.len(){
            let e=&edges[if round==1{edges.len()-1-j}else{j}];
            let a=e.d.active();
            if !w.clean_combat(){w=e.d.clone();counts[1]+=1;}
            w.install(a.clone());w.install(a);
            assert!(w.audit_compatible(&e.d));
            w.bad_revision();assert!(matches!(w.vstep(&e.f,e.i),Err(Outcome::Illegal)));w.bad_revision();
            assert!(matches!(w.vstep(&e.f,usize::MAX),Err(Outcome::Illegal)));
            assert!(w.audit_compatible(&e.d));
            let mut baseline=e.d.clone();let mut f=baseline.observe();
            let b=f.view().combat.unwrap();
            let c=baseline.environment().cd_native().combat.as_ref().unwrap();let p=&c.player;
            let mut cards=Vec::new();
            for u in p.hand.iter().chain(&p.draw).chain(&p.discard).chain(&p.exhaust){assert!(!cards.contains(u));cards.push(*u);}
            for (i,x)in b.hand.iter().enumerate(){
                if b.hand[..i].iter().any(|z|z.kind==x.kind){counts[2]+=1;break}
            }
            counts[3]+=p.pinned_top.len()as u64;counts[4]+=p.pinned_bottom.len()as u64;
            counts[5]+=u64::from(p.hand.len()==10);counts[6]+=u64::from(p.hand.is_empty());
            counts[7]+=u64::from(c.pending_choice.is_some());counts[8]+=u64::from(e.kind==5);
            counts[9]+=u64::from(e.kind==3||e.kind==4);counts[10]+=u64::from(e.draw);
            let (x,u,pc)=motion(&mut w,&e.f,e.i,true);
            let (y,v,qc)=advance(&mut baseline,&f,e.i);
            assert!(kind(&x)==kind(&y)&&u==v&&pc==qc&&w.audit_compatible(&baseline));
            if let (Ok(Ok(r)),Ok(Ok(s)))=(&x,&y){assert!(reduced(r,s))}
            assert_eq!(sts2_core::REP12_KNOWN.with(|v|v.get()),0);
            assert!(!sts2_core::REP12_OPEN.with(|v|v.get())&&!sts2_core::REP12_SPECULATIVE.with(|v|v.get()));
            if j==0{
                let mut a=e.d.clone();
                if a.filled(){
                    f=a.observe();
                    for i in 0..f.view().menu.len(){
                        let mut x=a.clone();let mut y=e.d.clone();y.install(a.active());
                        let (r,s,t)=advance(&mut x,&f,i);
                        let (u,v,z)=motion(&mut y,&f,i,true);
                        assert!(kind(&r)==kind(&u)&&s==v&&t==z&&x.audit_compatible(&y));
                        counts[11]+=1;
                    }
                }
            }
            if example.is_null()&&e.path.len()>=3&&e.kind==2{
                example=json!([e.path,e.i,format!("{:?}",f.view().menu)]);
            }
            counts[0]+=1;
        }
    }
    json!({"checks":edges.len(),"stress":counts,"example":example})
}
