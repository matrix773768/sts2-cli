//! For verified menu paths, observe the public PlayCard binding *before* each action.
//! Never execute the last action (either a C/terminal action or a random barrier).
fn route_bindings(d:&Driver,seq:&Value)->Value{
    let mut branch=Driver::from_environment(d.environment().search_copy(129));
    let mut f=branch.observe();
    let mut cards=vec![];
    let path=seq.as_array().unwrap();
    for (i,x) in path.iter().enumerate(){
        let raw=x.as_u64().unwrap() as usize;
        let v=f.view();
        let Some(local)=(0..v.menu.len()).find(|&k|f.native_index(k)==Some(raw)) else{return Value::Null};
        if let RunAction::PlayCard{hand_idx,..}=&v.menu[raw]{
            let c=&v.combat.unwrap().hand[*hand_idx as usize];
            cards.push(json!([i,c.kind,c.level,c.card_type]));
        }
        if i+1==path.len(){break}
        sts2_core::REP12_OPEN.with(|b|b.set(true));
        sts2_core::REP12_SPECULATIVE.with(|b|b.set(true));
        let moved=std::panic::catch_unwind(std::panic::AssertUnwindSafe(||branch.step(&f,local)));
        sts2_core::REP12_OPEN.with(|b|b.set(false));
        sts2_core::REP12_SPECULATIVE.with(|b|b.set(false));
        sts2_core::REP12_KNOWN.with(|v|v.set(0));
        if let Ok(Ok(next))=moved{f=next}else{return Value::Null}
    }
    json!(cards)
}
