use spire_engine::public::Board;

fn threat(b: &Board) -> Option<i32> {
    b.enemies.iter().filter(|e|e.hp>0).map(|e| match e.attack {
        Some((damage,hits)) => Some(damage.max(0)*i32::from(hits)),
        None if !e.visible_intents.is_empty() && e.visible_intents.iter().all(|i|!i.contains("Attack") && !i.contains("DeathBlow")) => Some(0),
        _ => None,
    }).sum()
}

// Every row is one observed decision interval. A pending choice has a separate
// status and no complete-action labels. A disappeared roster cannot license a kill.
fn observed(b:&Board, after:Option<&Board>, after_hp:i32, stable:bool, target:Option<usize>) -> (u8,[f32;7]) {
    let mut y=[-999.;7];
    if after.is_some_and(|c|c.choice.is_some()){return (1,y)}
    y[4]=(after_hp-b.hp) as f32/32.;
    let Some(c)=after else{return (2,y)};
    y[2]=(c.block-b.block) as f32/32.;
    y[3]=c.energy as f32/5.;
    if let (Some(a),Some(z))=(threat(b),threat(c)){y[6]=(a-z) as f32/32.;}
    if stable && b.enemies.len()==c.enemies.len() {
        let comparable=|i:usize| {
            let (u,v)=(&b.enemies[i],&c.enemies[i]);
            u.kind==v.kind && u.max_hp==v.max_hp && !u.kind.contains("WaterfallGiant")
        };
        if (0..b.enemies.len()).all(comparable) {
            y[1]=b.enemies.iter().zip(&c.enemies).map(|(u,v)|u.hp.max(0)-v.hp.max(0)).sum::<i32>() as f32/32.;
        }
        if let Some(i)=target.filter(|&i|i<b.enemies.len() && b.enemies[i].hp>0 && comparable(i)){
            y[0]=(b.enemies[i].hp-c.enemies[i].hp.max(0)) as f32/32.;
            if ordinary(&b.enemies[i].kind){y[5]=u8::from(c.enemies[i].hp<=0) as f32;}
        }
    }
    (if b.choice.is_some(){3}else{0},y)
}
