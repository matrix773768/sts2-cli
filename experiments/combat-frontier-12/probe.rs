// Offline only. A speculative branch never chooses an action after an
// unresolved revelation. Explicit conditional tapes use the regular driver.
use sts2_core::{REP12_SPECULATIVE as spec, REP12_OPEN as open, combat_loop::REP9B_PRE_DRAW as tap};
thread_local!{static CUT:std::cell::RefCell<Vec<V>>=Default::default();}
fn events()->V {
    assert_eq!(tr::dropped(),0);
    V::Array(tr::take().into_iter().map(|e|json!([e.target_id,e.hp_before,e.hp_after,
        e.source,e.dealer,e.target_uid,e.final_damage,e.blocked,e.source_stack])).collect())
}
fn cut(s:&sts2_core::CombatState,n:i32,_:bool){
    if n== -12{
        let e=events();
        CUT.with_borrow_mut(|v|v.push(json!([spire_engine::public::boundary_board(s),e])));
    }
}
fn end(d:&Driver,f:&Frame)->Option<i32>{
    if d.environment().outcome()==Some(Outcome::Death){Some(0)}
    else if f.view().combat.is_none() || d.environment().outcome().is_some(){Some(f.view().run.hp)}
    else{None}
}
fn obs(f:&Frame)->V{
    let v=f.view();
    json!({"b":v.combat,"m":v.menu.iter().map(|a|format!("{a:?}")).collect::<Vec<_>>(),"masked":v.masked})
}
fn extend(d:&Driver,f:&Frame,depth:usize,limit:usize,parent:usize,nodes:&mut Vec<V>,trunc:&mut usize){
    let v=f.view();let Some(b)=v.combat else{return};
    if limit==0{*trunc+=1;return}
    if depth==0 && b.choice.is_none(){return}
    for (a,op) in v.menu.iter().enumerate(){
        if v.masked==Some(a){continue}
        let play=matches!(op,Action::PlayCard{..});
        if play && depth==0 || !play && b.choice.is_none(){continue}
        if matches!(op,Action::DrinkPotion{..}|Action::DiscardPotion{..}|Action::EndTurn){continue}
        if nodes.len()>=nodes[0]["cap"].as_u64().unwrap()as usize+1{*trunc+=1;return}
        let mut t=d.clone();
        tr::clear();tr::set_armed(true);
        spec.with(|x|x.set(true));open.with(|x|x.set(true));
        let moved=std::panic::catch_unwind(std::panic::AssertUnwindSafe(||step(&mut t,f,a)));
        open.with(|x|x.set(false));spec.with(|x|x.set(false));
        tr::set_armed(false);
        let e=events();
        let draws=sts2_core::REP12_KNOWN.with(|x|x.replace(0));
        if draws>0&&b.enemies.iter().any(|v|v.kind.contains("Entomancer")||v.powers.iter().any(|(k,n)|k=="PersonalHive"&&*n>0)){
            nodes.push(json!({"p":parent,"a":a,"stop":"hive"}));continue
        }
        let next=match moved{
            Err(err)=>{
                if let Some(t)=err.downcast_ref::<sts2_core::OpenSettled>(){
                    nodes.push(json!({"p":parent,"a":a,"end":t.0,"events":e}));
                }else if let Some(s @ ("rep12-draw"|"rep12-chance"|"rep12-c"))=err.downcast_ref::<&str>().copied(){
                    nodes.push(json!({"p":parent,"a":a,"stop":s}));
                }else{std::panic::resume_unwind(err)}
                continue
            }
            Ok(Err(err))=>{nodes.push(json!({"p":parent,"a":a,"error":err}));*trunc+=1;continue}
            Ok(Ok(n))=>n
        };
        let i=nodes.len();
        if let Some(hp)=end(&t,&next){
            nodes.push(json!({"p":parent,"a":a,"end":hp,"events":e}));continue
        }
        let y=next.view().combat.unwrap();
        if y.turn!=b.turn||y.phase!=b.phase{
            nodes.push(json!({"p":parent,"a":a,"stop":"next-window"}));continue
        }
        let mut z=obs(&next);
        z["p"]=json!(parent);z["a"]=json!(a);z["events"]=e;z["draws"]=json!(draws);
        nodes.push(z);
        extend(&t,&next,depth-usize::from(play),limit-1,i,nodes,trunc);
    }
}
fn solve(q:&V,d:&Driver,f:&Frame)->Res<V>{
    let (mut d,mut f)=(d.clone(),f.clone());
    let seq=q["tape"].as_array().unwrap();
    let mut trace=vec![];
    for i in 0..=seq.len(){
        for pair in ["fork","fork2"]{
            if q[pair][0].as_u64()==Some(i as u64){
                d=sealed(&d,&f,q[pair][1].as_u64().unwrap())?;f=d.observe();
            }
        }
        if i==seq.len(){break}
        let a=seq[i].as_u64().unwrap()as usize;
        if a>=f.view().menu.len()||f.view().masked==Some(a){return Err(format!("illegal {i}/{a}"))}
        let mut frame=if q["trace"]==true{obs(&f)}else{V::Null};
        tr::clear();tr::set_armed(true);
        tap.with(|t|t.set(Some(cut)));
        let g=step(&mut d,&f,a);
        tap.with(|t|t.set(None));tr::set_armed(false);
        let cuts=CUT.with_borrow_mut(std::mem::take);
        let e=events();
        if q["trace"]==true||!cuts.is_empty(){
            frame["i"]=json!(i);frame["a"]=json!(a);frame["cuts"]=json!(cuts);frame["events"]=e;
            trace.push(frame);
        }
        f=g?;
    }
    let mut nodes=vec![];let mut trunc=0;
    let hp=end(&d,&f);
    if hp.is_none(){
        let mut root=obs(&f);
        root["cap"]=json!(q["cap"].as_u64().unwrap_or(1024));nodes.push(root);
        let depth=q["depth"].as_u64().unwrap_or(0) as usize;
        if depth>0{extend(&d,&f,depth,depth+8,0,&mut nodes,&mut trunc)}
    }
    Ok(json!({"trail":trace,"nodes":nodes,"unresolved":trunc,"end":hp}))
}
fn main(){
    let mut root=None;
    let mut out=std::io::BufWriter::new(std::io::stdout());
    for s in std::io::stdin().lock().lines(){
        let q:V=serde_json::from_str(&s.unwrap()).unwrap();
        if q["seed"].is_number(){root=Some(replay(&q).unwrap())}
        let (d,f)=root.as_ref().unwrap();
        let res=solve(&q,d,f).unwrap_or_else(|msg|json!({"error":msg}));
        serde_json::to_writer(&mut out,&res).unwrap();writeln!(out).unwrap();out.flush().unwrap();
    }
}
