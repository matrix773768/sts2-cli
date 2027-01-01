// Offline witness generation only. A prefix must stop in live combat before
// any information barrier. Terminal, pending, disappearing target and RNG
// are not successful stops in this restricted question.
use sts2_core::{REP12_SPECULATIVE as spec,REP12_OPEN as open,combat_loop::REP9B_PRE_DRAW as tap};
thread_local!{static CUT:std::cell::RefCell<Vec<V>>=Default::default();}
fn cut(s:&sts2_core::CombatState,n:i32,_:bool){
    if n== -12{
        let events:Vec<_>=tr::take().into_iter().filter(|e|e.target_id=="rep9d_hp").map(|e|(e.hp_before,e.hp_after)).collect();
        CUT.with_borrow_mut(|a|a.push(json!([spire_engine::public::boundary_board(s),events])));
    }
}
fn search(d:&Driver,f:&Frame,b:&Board,depth:u32,path:&mut Vec<usize>,nodes:&mut Vec<V>,counts:&mut [i32;4],cap:usize){
    let v=f.view();
    for (j,a) in v.menu.iter().enumerate(){
        if v.masked==Some(j)||!matches!(a,Action::PlayCard{..}){continue}
        if counts[0] as usize>=cap{counts[3]+=1;return}
        counts[0]+=1;
        let mut t=d.clone();
        spec.with(|v|v.set(true));open.with(|v|v.set(true));
        let moved=std::panic::catch_unwind(std::panic::AssertUnwindSafe(||step(&mut t,f,j)));
        spec.with(|v|v.set(false));open.with(|v|v.set(false));
        let drew=sts2_core::REP12_KNOWN.with(|v|v.replace(0));
        if drew>0&&b.enemies.iter().any(|e|e.kind.contains("Entomancer")||e.powers.iter().any(|(k,n)|k=="PersonalHive"&&*n>0)){counts[1]+=1;continue}
        let next=match moved{
            Err(e)=>{
                if e.is::<sts2_core::OpenSettled>() || matches!(e.downcast_ref::<&str>(),Some(&"rep12-draw"|&"rep12-chance"|&"rep12-c")){counts[1]+=1;}
                else{counts[2]+=1}
                continue
            }
            Ok(Err(_))=>{counts[2]+=1;continue}
            Ok(Ok(g))=>g
        };
        let Some(y)=next.view().combat else{continue};
        if t.environment().outcome().is_some()||y.choice.is_some()||y.turn!=b.turn||y.phase!=b.phase||y.enemies.len()!=b.enemies.len()
           ||y.enemies.iter().zip(&b.enemies).any(|(u,v)|u.kind!=v.kind||u.hp<=0||u.hp>=1000000){continue}
        path.push(j);
        nodes.push(json!([path,b.enemies[0].hp-y.enemies[0].hp,y.block,y.energy,y.hp,format!("{a:?}")]));
        if depth>1{search(&t,&next,b,depth-1,path,nodes,counts,cap)}
        path.pop();
    }
}
fn process(q:&V,d:&Driver,f:&Frame)->Res<V>{
    let (mut d,mut f)=(d.clone(),f.clone());
    let mut cuts=vec![];let mut trail=vec![];
    let seq=q["tape"].as_array().unwrap();
    for (i,j) in seq.iter().enumerate(){
        if q["at"].as_u64()==Some(i as u64){
            d=sealed(&d,&f,q["key"].as_u64().unwrap())?;
            f=d.observe();
        }
        let a=j.as_u64().unwrap()as usize;
        let detail=format!("{:?}",f.view().menu[a]);
        tap.with(|t|t.set(Some(cut)));
        let (g,events)=real(&mut d,&f,a)?;
        tap.with(|t|t.set(None));
        let seen=CUT.with_borrow_mut(std::mem::take);
        let mut prior=vec![];
        for (k,c) in seen.iter().enumerate(){
            let mut solutions=vec![];let mut counts=[0;4];let mut obs=V::Null;
            if let Some(b)=g.view().combat.filter(|_|k+1==seen.len() && d.environment().outcome().is_none()){
                obs=visible(&g);
                if b.choice.is_none()&&!b.enemies.is_empty()&&b.enemies.iter().all(|e|e.hp>0&&e.hp<1000000) && q["solve"]==true{
                    search(&d,&g,b,2,&mut vec![],&mut solutions,&mut counts,q["cap"].as_u64().unwrap_or(256)as usize);
                }
            }
            prior.extend(c[1].as_array().unwrap().clone());
            cuts.push(json!({"c":c[0],"d":obs,"i":i,"n":counts,"paths":solutions,"before":prior.len()}));
        }
        prior.extend(events.iter().map(|e|json!(e)));
        trail.push(json!([detail,prior]));
        f=g;
    }
    let end=if d.environment().outcome()==Some(Outcome::Death){Some(0)}else if f.view().combat.is_none()||d.environment().outcome().is_some(){Some(f.view().run.hp)}else{None};
    Ok(json!({"cuts":cuts,"trail":trail,"end":end,"last":if end.is_none(){visible(&f)}else{V::Null}}))
}
fn main(){
    let mut root=None;
    let mut out=std::io::BufWriter::new(std::io::stdout());
    for s in std::io::stdin().lock().lines(){
        let q:V=serde_json::from_str(&s.unwrap()).unwrap();
        if q["seed"].is_number(){root=Some(replay(&q).unwrap())}
        let (d,f)=root.as_ref().unwrap();
        let res=process(&q,d,f).unwrap();
        serde_json::to_writer(&mut out,&res).unwrap();writeln!(out).unwrap();out.flush().unwrap();
    }
}
