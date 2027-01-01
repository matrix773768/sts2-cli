
// Bounded local policy tree. Stop at C before the next draw.
// An unknown chance outcome never becomes a certificate.
struct Cut121(V);
fn walk(q:&V,d:&Driver,f:&Frame,depth:usize,limit:usize,parent:usize,nodes:&mut Vec<V>,trunc:&mut usize){
    let v=f.view();let Some(b)=v.combat else{return};
    if limit==0{*trunc+=1;return}
    for (a,op) in v.menu.iter().enumerate(){
        if v.masked==Some(a){continue}
        let play=matches!(op,Action::PlayCard{..});
        let pass=matches!(op,Action::EndTurn);
        if (play && depth==0)||(!play && !pass && b.choice.is_none()){continue}
        if matches!(op,Action::DrinkPotion{..}|Action::DiscardPotion{..}){continue}
        if nodes.len()>nodes[0]["cap"].as_u64().unwrap()as usize{*trunc+=1;return}
        let mut t=d.clone();
        tr::clear();tr::set_armed(true);
        tap.with(|x|x.set(Some(cut)));
        spec.with(|x|x.set(true));open.with(|x|x.set(true));
        let moved=std::panic::catch_unwind(std::panic::AssertUnwindSafe(||step(&mut t,f,a)));
        open.with(|x|x.set(false));spec.with(|x|x.set(false));
        tap.with(|x|x.set(None));tr::set_armed(false);
        let e=events();
        let draws=sts2_core::REP12_KNOWN.with(|x|x.replace(0));
        let mut z=json!({"p":parent,"a":a,"events":e,"pass":pass,"draws":draws,"play":play});
        if draws>0&&b.enemies.iter().any(|v|v.kind.contains("Entomancer")||v.powers.iter().any(|(k,n)|k=="PersonalHive"&&*n>0)){
            z["stop"]=json!("hive");nodes.push(z);continue
        }
        match moved{
            Err(err)=>{
                if let Some(t)=err.downcast_ref::<sts2_core::OpenSettled>(){
                    z["end"]=json!(t.0);
                }else if let Some(t)=err.downcast_ref::<Cut121>(){
                    z["c"]=t.0.clone();
                }else if let Some(s @ ("rep12-draw"|"rep12-chance"|"rep12-c"))=err.downcast_ref::<&str>().copied(){
                    z["stop"]=json!(s);
                }else{std::panic::resume_unwind(err)}
            }
            Ok(Err(err))=>{z["error"]=json!(err);*trunc+=1;}
            Ok(Ok(next))=>{
                if let Some(hp)=end(&t,&next){z["end"]=json!(hp)}
                else{
                    let i=nodes.len();
                    let w=obs(&next);
                    for k in ["b","m","masked"]{z[k]=w[k].clone()}
                    z["ids"]=json!(t.environment().lineage121());
                    nodes.push(z);
                    walk(q,&t,&next,depth-usize::from(play),limit-1,i,nodes,trunc);
                    continue
                }
            }
        }
        nodes.push(z)
    }
}
