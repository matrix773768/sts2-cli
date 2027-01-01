// The root has already paid its first hand and reached a new public observation.
// No inner price uses the still-hidden tail of that outer trajectory. Evaluate
// suggested first actions on a common set of independently redetermined copies.
// Each hand has its own nested decision. Nothing is committed to the live driver.
fn look7(d:&mut Driver,job:Run7)->Value{
    let frame=d.observe();
    let v=frame.view();let b=v.combat.unwrap();
    por::forget();
    let order=por::rank(v,6,&[]);
    let mut actions=vec![order[0]];
    let breadth=job.policy/10%10;
    let mut nominate=|action:usize|{
        if actions.len()<4 && !actions.contains(&action) && !matches!(v.menu[action],DiscardPotion{..}){
            actions.push(action);
        }
    };
    if order.len()>1 {
        for style in [14,22]{
            nominate(por::rank7(v,&[],&por::Budget7::new(b,style))[0]);
        }
        if breadth>0 {
            for &i in order.iter().skip(1).take(breadth){nominate(i);}
        }
    }
    let folds=if actions.len()==1{1}else{match job.policy%10{0=>2,1=>4,_=>panic!("folds")}};
    let mut values=vec![];
    let mut effort=0;
    let carry=SEVEN_BOUND.with_borrow_mut(std::mem::take);
    for j in 0..folds{
        // The ticket depends solely on publicly available turn and fold number.
        // Choosing a style in fold j will use only the scores from *other* folds.
        let key=6_900_000_000_000_000+u64::from(b.turn)*1_000_003+j as u64*79_001;
        let mut conditional=Driver::from_environment(d.environment().paired_world(key));
        let f=conditional.observe();let q=f.view();
        assert!(q.combat==v.combat && q.menu==v.menu && q.masked==v.masked);
        let mut row=vec![];
        for &a in &actions{
            assert!(a<v.menu.len()&&v.masked!=Some(a));
            let rule=Run7{depth:1,cap:224,policy:0,full:job.full,detail:job.detail};
            let result=outcomes7(conditional.clone(),f.clone(),&[a],rule);
            effort+=result["n"].as_u64().unwrap();
            row.push(result);
        }
        values.push(row);
    }
    SEVEN_BOUND.with_borrow_mut(|x|*x=carry);
    por::forget();
    let labels:Vec<_>=actions.iter().map(|&i|audit_binding(v,i)).collect();
    let mut output=json!({"turn":b.turn,"hp":b.hp,"energy":b.energy,"incoming":incoming(v),
        "labels":labels,"actions":actions,"work":effort,"inner":values});
    if job.detail>=2 {output["observation"]=json!(b);}
    output
}
