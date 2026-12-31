// Each replica uses its own newly randomized legal continuation, not the
// primary's future. Pair the *other* rollout columns across the four hands.
fn witness10(d:&Driver,atlas:&Atlas,salt:u64,counter:&mut usize)->Option<[f64;5]>{
    fn done(d:&Driver,f:&Frame)->Option<f64>{
        if f.view().combat.is_none()||d.environment().outcome().is_some(){
            Some(if d.environment().outcome()==Some(Outcome::Death){0.}else{f.view().run.hp as f64})
        }else{None}
    }
    let mut replica=d.clone();
    let first=replica.observe();
    if let Some(h)=done(d,&first){return Some([h;5])}
    let (mut w,mut f)=visible(d,first.view(),ticket_fr(salt,275,0))?;
    por::forget();
    let mut path=vec![];let initial=f.view().combat?.turn;
    let mut turn=initial;
    let mut mark=None;
    let mut end_count=0;
    for _ in 0..112{
        let v=f.view();let b=v.combat?;
        if b.turn!=turn{
            turn=b.turn;por::forget();path.clear();
            if mark.is_none(){
                let (parts,_)=outcome9(&w,&f,atlas);
                mark=Some([parts[1],parts[2],parts[4],parts[0],0.]);
            }
        }
        let a=*por::rank(v,6,&path).first()?;
        if matches!(v.menu[a],EndTurn){
            let restored=w.observe();
            let (mut env,frame)=visible(&w,restored.view(),ticket_fr(salt,276+(turn-initial)as u64,end_count))?;
            end_count+=1;
            f=advance(&mut env,&frame,a)?;w=env;
        }else{f=advance(&mut w,&f,a)?}
        *counter+=1;path.push(a);
        if let Some(h)=done(&w,&f){
            let mut out=mark.unwrap_or([h;5]);out[4]=h;
            por::forget();
            return Some(out)
        }
    }
    None
}
