// Only the proposal / frozen rollout policy sees these priorities. No score reaches features.
fn prefer(f:&Frame,a:A,style:u8)->i32{
    use A::*;
    let v=f.view();
    let Some(b)=v.combat else{
        return match a{
            DiscardPotion{..}|UsePotionOutOfCombat{..}|ShopRemoveCard{..}=>-100,
            LeaveShop|ProceedRewards|PickBossRelic{..}|SmithCard{..}=>30,
            PickCardReward{idx:None}|RestOption{idx:0}=>35,
            TakeReward{idx}=>if !v.run.rewards.iter().any(|(j,s)|idx==*j&&s.contains("Potion")){42}else{0},
            ConfirmDeckSelection=>-8,
            _=>5
        }
    };
    let incoming=b.enemies.iter().filter_map(|e|e.attack).map(|(d,n)|d*(n as i32)).sum::<i32>();
    let gap=(incoming-b.block).max(0);
    let focus=|t:Option<u32>|t.and_then(|j|b.enemies.get(j as usize)).map_or(0,|e|(100-e.hp-e.block).clamp(-5,85));
    match a{
        PlayCard{hand_idx,target}=>{
            let c=&b.hand[hand_idx];let k=c.kind.as_str();
            let g=c.block.max(0);
            let x=focus(target);
            let mut base=30+(c.cost==0)as i32*45;
            if c.card_type=="Power" {base+=if style==1{15}else{225}}
            if c.damage>0 || c.card_type=="Attack" {
                base+=75+x+c.damage.min(60)*4;
                if target.and_then(|j|b.enemies.get(j as usize)).is_some_and(|e|e.hp+e.block<=c.damage){base+=600}
                if k=="Bash"||k=="Thunderclap"{base+=90}
            }
            if g>0{base+=if style==1{0}else{g.min(gap)*24+((gap>=3)as i32)*95}}
            if matches!(k,"Inflame"|"Flex"|"BattleTrance"|"Offering"|"Bloodletting"|"Corruption"|"DemonForm"|"LimitBreak"|"Rage"|"DarkEmbrace"){base+=260}
            if matches!(k,"PommelStrike"|"ShrugItOff"|"BurningPact"|"TrueGrit"|"Armaments"|"Headbutt"){base+=38}
            if style==2{base+=g.min(gap)*50}
            if style==3{base+=if c.card_type=="Power"||c.card_type=="Skill" {300}else{0}}
            base
        }
        DrinkPotion{potion_slot,target}=>{
            let name=b.potions.get(potion_slot).map(String::as_str).unwrap_or("");
            if name.contains("Fairy")||name.contains("Smoke")||name.contains("Fruit")||name.contains("Entropic")||name.contains("PotionOfCapacity"){return -1000}
            if style==4 || gap>=b.hp || (b.hp*3<=b.max_hp&&gap>=6) {310+focus(target)} else {-20}
        }
        CombatResolveChoice{option:Some(_)}|CombatResolveChoiceTakeFirst{count:1..}=>510,
        CombatResolveChoice{..}|CombatResolveChoiceTakeFirst{..}=>50,
        EndTurn=>0,
        _=>-300
    }
}
fn choose(f:&Frame,style:u8)->Option<usize>{
    (0..f.view().menu.len()).filter_map(|k|{
        let j=f.native_index(k)?;Some((prefer(f,f.view().menu[j],style),std::cmp::Reverse(k)))
    }).max().map(|x|x.1.0)
}
fn arrive(q:&V)->V{
    let(mut d,mut f)=begin(q["seed"].as_u64().unwrap()as u32);
    assert_eq!(d.environment().cd_native().run_state.ascension_level,10);
    let prescribed=q["actions"].as_array().unwrap();
    let(mut ext,mut fights,mut active,mut turns)=(vec![],Vec::<V>::new(),false,vec![]);
    let mut last=0;
    let mut status="cap".to_string();
    for i in 0..prescribed.len()+700{
        let v=f.view();
        if let Some(b)=v.combat{
            if !active{
                fights.push(json!([i,v.run.act,d.environment().encounter(),b.hp,b.max_hp,v.run.floor,v.run.deck.len()]));
                active=true;last=0;
            }
            if last!=b.round {turns.push((fights.len()-1,i,b.round));last=b.round}
        }else{active=false}
        if d.environment().outcome().is_some(){status=v.run.phase.clone();break}
        let k=if let Some(raw)=prescribed.get(i){
            let Some(k)=locate(&f,raw.as_u64().unwrap()as usize)else{status=format!("mismatch-{i}");break};
            k
        }else{
            if v.run.act<2 {status="short".into();break}
            let Some(k)=choose(&f,0)else{status="empty".into();break};
            ext.push(f.native_index(k).unwrap());k
        };
        match d.step(&f,k){Ok(next)=>f=next,Err(x)=>{status=format!("error-{i}-{x:?}");break}}
    }
    assert!(Environment::take_assists().is_empty());
    json!({"status":status,"ext":ext,"fights":fights,"turns":turns,"end":[f.view().run.act,f.view().run.hp,f.view().run.phase],"deck":f.view().run.deck.len()})
}

// A speculative action stops inside the original interpreter, before RNG access.
// Never advance the unwound copy. Receipt replays the whole last command.
#[derive(Clone)]
struct End {
    path:Vec<usize>, c:i32, kind:&'static str, b:Option<Board>, source:String,
    target:i32, known:usize, mem:V, paid:Vec<(i32,i32)>
}
fn barrier(_:&sts2_core::CombatState,n:i32,_:bool){
    if n == -12 {std::panic::resume_unwind(Box::new("rep12-c"))}
}
fn record<T>(apply:impl FnOnce()->T)->(T,Vec<(i32,i32)>){
    tr::clear();tr::set_armed(true);
    let value=apply();tr::set_armed(false);
    assert_eq!(tr::dropped(),0);
    (value,tr::take().iter().filter(|e|e.target_id=="rep9d_hp").map(|e|(e.hp_before,e.hp_after)).collect())
}
fn bill(v:&[(i32,i32)])->i32{v.iter().map(|(a,b)|(a-b).max(0)).sum()}
fn shadow(root:&Driver,forced:Option<usize>,style:u8)->Result<End,String>{
    use sts2_core::{REP12_SPECULATIVE as spec,REP12_OPEN as open,REP12_KNOWN as known,combat_loop::REP9B_PRE_DRAW as tap};
    let mut d=Driver::from_environment(root.environment().search_copy(2015));let mut f=d.observe();
    let mut z=End{path:vec![],c:0,kind:"",b:None,source:String::new(),target:-1,known:0,mem:V::Null,paid:vec![]};
    for depth in 0..22{
        let i=if depth==0 {forced.or_else(||choose(&f,style))}else{choose(&f,0)}.ok_or("no action")?;
        let b=f.view().combat.unwrap();
        let a=f.view().menu[f.native_index(i).unwrap()];
        let(src,tgt)=match a {
            A::EndTurn=>("end",None),
            A::PlayCard{hand_idx,target}=>(&b.hand[hand_idx].kind[..],target),
            A::DrinkPotion{potion_slot,target}=>(&b.potions[potion_slot][..],target),
            _=>("choice",None)
        };
        z.path.push(i);z.source=src.to_owned();z.target=tgt.map_or(-1,|k|k as i32);
        assert!(!spec.with(|v|v.replace(true)));open.with(|v|v.set(true));tap.with(|v|v.set(Some(barrier)));
        sts2_core::PENDING_5.with(|v|v.set(-1));
        let (m,h)=record(||std::panic::catch_unwind(std::panic::AssertUnwindSafe(||d.step(&f,i))));
        spec.with(|v|v.set(false));open.with(|v|v.set(false));tap.with(|v|v.set(None));
        z.known+=known.with(|c|c.replace(0));z.c+=bill(&h);z.paid.extend(h);
        match m{
            Ok(Ok(after))=>{
                if let Some(b)=after.view().combat{
                    if b.choice.is_some() || matches!(a,A::EndTurn) || b.round!=f.view().combat.unwrap().round{
                        z.kind=if b.choice.is_some(){"choice"}else{"turn"};
                        z.mem=memory(d.environment().cd_native().combat.as_ref().unwrap(),-1);z.b=Some(b.clone());return Ok(z)
                    }
                    f=after;continue
                }
                z.kind=if d.environment().cd_native().run_state.current_hp>0{"win"}else{"dead"};
                return Ok(z)
            }
            Ok(Err(x))=>return Err(format!("{x:?}")),
            Err(e)=>{
                if e.is::<sts2_core::OpenSettled>(){z.kind="win";return Ok(z)}
                z.kind=match e.downcast_ref::<&str>(){
                    Some(&"rep12-c")=>"start",
                    Some(&"rep12-draw")=>"draw",
                    Some(&"rep12-chance")=>"random",
                    _=>std::panic::resume_unwind(e)
                };
                let s=d.environment().cd_native().combat.as_ref().ok_or("missing chance state")?;
                if s.is_over {return Err("settling".into())}
                let due=sts2_core::PENDING_5.with(|v|v.replace(-1));
                z.mem=memory(s,due);
                z.b=Some(spire_engine::public::board(s));
                return Ok(z)
            }
        }
    }
    Err("depth".into())
}
fn allowed(b:&Board,a:A)->bool{
    if let A::DrinkPotion{potion_slot,..}=a {
        let p=&b.potions[potion_slot];
        return !(p.contains("Smoke")||p.contains("Fairy")||p.contains("Entropic")||p.contains("Fruit"))
    }
    matches!(a,A::PlayCard{..}|A::EndTurn|A::CombatResolveChoice{..}|A::CombatResolveChoiceTakeFirst{..})
}
fn clean(d:&Driver)->Result<(),String>{
    let s=d.environment().cd_native().combat.as_ref().ok_or("missing combat")?;
    let p=&s.player;
    if p.deferred_draw_order || !s.allies.is_empty(){return Err("format".into())}
    if p.pinned_top.iter().chain(&p.pinned_bottom).any(|x|!p.draw.contains(x)){return Err("stale-pin".into())}
    Ok(())
}
fn menu(d:&Driver,f:&Frame)->Result<Vec<End>,String>{
    clean(d)?;
    let mut paths:Vec<End>=vec![];
    let mut copy=Driver::from_environment(d.environment().paired_world(770));
    let u=copy.observe();
    if u.view().combat!=f.view().combat || u.view().menu!=f.view().menu{return Err("different-public".into())}
    let v=f.view();
    for (i,a) in v.menu.iter().enumerate(){
        if !allowed(v.combat.unwrap(),*a){continue}
        let z=shadow(d,Some(i),0)?;
        if !paths.iter().any(|y|z.path==y.path || (z.kind==y.kind && z.c==y.c && z.b.is_none() && y.b.is_none())){paths.push(z)}
    }
    if paths.is_empty(){return Err("no menu".into())}
    Ok(paths)
}
fn paid_step(d:&mut Driver,f:&mut Frame,k:usize)->Result<Vec<(i32,i32)>,String>{
    sts2_core::PENDING_5.with(|v|v.set(-1));
        let (m,h)=record(||d.step(f,k));
    *f=m.map_err(|x|format!("physical {x:?}"))?;
    Ok(h)
}
fn execute(d:&mut Driver,f:&mut Frame,z:&End)->Result<Vec<(i32,i32)>,String>{
    let mut events=vec![];
    for &i in &z.path{
        if f.view().combat.is_none() || f.native_index(i).is_none(){return Err("early".into())}
        events.extend(paid_step(d,f,i)?);
    }
    if !events.starts_with(&z.paid){return Err("paid-prefix".into())}
    if z.b.is_none(){
        if f.view().combat.is_some() || bill(&events)!=z.c || (d.environment().cd_native().run_state.current_hp<=0)!=(z.kind=="dead"){return Err("terminal".into())}
    }
    if z.kind=="choice" && z.b.as_ref()!=f.view().combat{return Err("choice".into())}
    Ok(events)
}
fn frozen(d:&mut Driver,f:&mut Frame)->Result<(i32,bool,usize),String>{
    let mut y=0;
    for n in 0..250{
        if f.view().combat.is_none(){return Ok((y,d.environment().cd_native().run_state.current_hp<=0,n))}
        y+=bill(&paid_step(d,f,choose(f,0).ok_or("stuck")?)?);
    }
    Err("250".into())
}
fn item(z:&End)->V{
    json!({"path":z.path,"kind":z.kind,"target":z.target,"source":z.source,"c":z.c,"paid":z.paid,"known":z.known,"mem":z.mem,"z":z.b})
}
fn lesson(d:&Driver,f:&Frame,q:&V)->Result<V,String>{
    let tickets=q["tickets"].as_array().unwrap();
    let cap=q["cap"].as_u64().unwrap()as usize;
    let subset=q["select"].as_u64().unwrap();
    let probe=q["audit"]==true;
    let mut t=Instant::now();
    let paths=menu(d,f)?;
    let mut order=(0..paths.len()).collect::<Vec<_>>();
    order.sort_by_key(|&i|std::cmp::Reverse(prefer(f,f.view().menu[paths[i].path[0]],0)));
    let mut h=order.split_off(1);
    if h.len()+1>cap{
        use rand::{SeedableRng,seq::SliceRandom};
        h.shuffle(&mut rand::rngs::StdRng::seed_from_u64(subset));h.truncate(cap-1);
    }
    order.extend(h);
    let proposal=t.elapsed().as_nanos()as u64;t=Instant::now();
    if probe{
        let mut twin=Driver::from_environment(d.environment().paired_world(313245));
        let ff=twin.observe();assert_eq!(ff.view().combat,f.view().combat);
        assert_eq!(ff.view().menu,f.view().menu);
        let cloned=menu(&twin,&ff)?;
        assert_eq!(cloned.iter().map(item).collect::<Vec<_>>(),paths.iter().map(item).collect::<Vec<_>>());
    }
    let mut rows=vec![];
    for &i in &order{
        let z=&paths[i];
        let mut row=item(z);
        let mut out=vec![];
        for ticket in tickets{
            let mut r=Driver::from_environment(d.environment().paired_world(ticket.as_u64().unwrap()));
            let mut frame=r.observe();
            let h=execute(&mut r,&mut frame,z)?;
            let(p,dead,steps)=frozen(&mut r,&mut frame)?;
            out.push((p+bill(&h),dead,bill(&h),steps));
        }
        row["y"]=json!(out);
        row["pi"]=json!(if i==order[0] || paths.len()<=cap {1.0}else{(cap-1)as f64/(paths.len()-1)as f64});
        rows.push(row);
    }
    Ok(json!({"count":paths.len(),"rows":rows,"ns":[proposal,t.elapsed().as_nanos()as u64],"actual":if probe{view(d,f)}else{V::Null}}))
}
fn eligible(f:&Frame)->bool{
    let v=f.view();let b=v.combat.unwrap();
    !(v.run.deck.iter().any(|a|a.kind=="ExpectAFight") && (v.run.deck.iter().any(|a|a.kind=="HellraiserCard")||b.potions.iter().any(|a|a=="PowerPotion")))
}
fn gather(q:&V)->V{
    let(mut d,mut f)=begin(q["seed"].as_u64().unwrap()as u32);
    let mut rows=vec![];
    let mut offset=0;
    let actions=q["actions"].as_array().unwrap();
    for r in q["points"].as_array().unwrap(){
        let target=r["off"].as_u64().unwrap()as usize;
        assert!(target>=offset);
        for raw in &actions[offset..target]{
            let Some(k)=locate(&f,raw.as_u64().unwrap()as usize)else{return json!({"error":"prefix","rows":rows})};
            match d.step(&f,k){Ok(new)=>f=new,Err(x)=>return json!({"error":format!("{x:?}"),"rows":rows})}
        }
        offset=target;
        assert_eq!(f.view().run.act,r["act"].as_u64().unwrap()as u8);
        assert_eq!(d.environment().encounter().unwrap().0,r["enc"].as_str().unwrap());
        let result=if !eligible(&f){Err("rule".into())}
        else if q["scan"]==true{clean(&d).map(|_|V::Null)}
        else{lesson(&d,&f,r)};
        rows.push(result.unwrap_or_else(|x|json!({"error":x})));
    }
    assert!(Environment::take_assists().is_empty());
    json!({"rows":rows})
}

fn memory(s:&sts2_core::CombatState,due:i32)->V{
    let l=&s.combat_log;
    let p=&s.player;
    let mut stats=vec![];
    let mut triggers=vec![];
    for id in s.player_power_uids(){
        let w=s.powers.get_by_id(id.0).unwrap();
        // Only known public countdown and payload. Other interpreter counters are not imported.
        if format!("{:?}",w.kind)=="TheBomb"{triggers.push((w.amount,w.counter))}
    }
    for (j,id) in s.enemy_uids.iter().enumerate(){
        stats.push((j,p.powered_hits_by_target_this_turn.iter().find(|(k,_)|id==k).map_or(0,|v|v.1)));
    }
    let kept=p.hand.iter().enumerate().filter(|(_,u)|p.retain_this_turn.contains(u)).map(|(i,_)|i).collect::<Vec<_>>();
    json!({"owed":due,"bombs":triggers,"hits":stats,"retained":kept,
           "counters":[p.skills_played_this_turn,p.card_plays_started_this_turn,p.powered_hits_this_turn,
            l.cards_drawn_by_effect_this_turn,l.cards_exhausted_this_turn,l.cards_exhausted_this_combat,
            l.energy_spent_this_turn,l.card_plays_finished_this_turn,l.cards_discarded_this_turn]})
}

// Each run gets the same original public entry. No access to arrival actions
// after entry. No policy branching on the external ticket, future, or log.
static MODELS5:std::sync::OnceLock<Vec<online5::Reader5>>=std::sync::OnceLock::new();
fn boot(){
    let names=std::env::var_os("MODELS_N5").unwrap_or_default();
    MODELS5.get_or_init(||std::env::split_paths(&names).filter(|p|!p.as_os_str().is_empty())
        .map(|p|online5::Reader5::open(p.to_str().unwrap())).collect());
}
fn price_native(m:usize,z:&End)->(f32,f32){
    if z.b.is_none(){return (0.,if z.kind=="dead"{1.}else{0.})}
    let p=MODELS5.get().unwrap();
    let x=native_facts(&json!(z.b.as_ref().unwrap()),&z.mem,z.kind,&z.source,z.target);
    p[m].predict(&x,true,false)
}
fn battle5(mut d:Driver,mut f:Frame,mode:i32,first:bool)->Result<V,String>{
    let clock=Instant::now();
    let mut loss=0;let mut n=0;
    let mut pots=0;let mut quotes=0;
    let mut times=[0u64;3];
    let mut steps=Vec::new();let mut decisions=0;let mut misses=Vec::<String>::new();
    let mut handoffs=0;let mut fees=vec![];
    let mut done=false;
    let mut proof=vec![];
    while n<250 {
        if f.view().combat.is_none(){done=true;break}
        let mut chosen=vec![];let mut result=None;
        if mode>=0 && (!first || n==0){
            let at=Instant::now();
            let m=if eligible(&f){menu(&d,&f)}else{Err("rule".into())};
            times[0]+=at.elapsed().as_nanos() as u64;
            match m{
                Err(s)=>misses.push(s),
                Ok(a)=>{
                    let at=Instant::now();
                    let mut best=(f32::INFINITY,0);
                    let mut summary=vec![];
                    for (j,z)in a.iter().enumerate(){
                        let (u,dd)=price_native(mode as usize,z);
                        quotes+=z.b.is_some()as usize;
                        let total=z.c as f32+u+128.*dd;
                        summary.push((z.path[0],z.c,u,dd,z.kind));
                        if total<best.0{best=(total,j)}
                    }
                    times[1]+=at.elapsed().as_nanos()as u64;
                    let x=&a[best.1];decisions+=1;
                    proof.push((n,best.1,summary));
                    chosen.extend(&x.path);
                    result=Some((x.paid.clone(),x.kind));
                }
            }
        }
        let at=Instant::now();
        if chosen.is_empty(){
            handoffs+=1;
            chosen.push(choose(&f,0).ok_or("empty")?)
        }
        let k=fees.len();
        for j in chosen{
            let a=f.view().menu[f.native_index(j).ok_or("prefix")?];
            pots+=matches!(a,A::DrinkPotion{..})as usize;
            let h=paid_step(&mut d,&mut f,j)?;
            steps.push((j,bill(&h)));loss+=bill(&h);fees.extend(h);n+=1;
        }
        if let Some((events,kind))=result{
            if !fees[k..].starts_with(&events){return Err("receipt".into())}
            if matches!(kind,"win"|"dead")&&f.view().combat.is_some(){return Err("terminal".into())}
        }
        times[2]+=at.elapsed().as_nanos() as u64;
    }
    if !done{return Err("cap".into())}
    let rem=d.environment().cd_native().run_state.current_hp;
    let ns=clock.elapsed().as_nanos()as u64;
    Ok(json!({"loss":loss,"hp":rem,"death":rem<=0,"steps":steps,"events":fees,"pots":pots,
               "quotes":quotes,"parts":times,"wall":ns,"menus":decisions,"miss":misses,"plain":handoffs,"trace":proof}))
}
fn real(q:&V)->Result<V,String>{
    let(mut d,mut f)=begin(q["seed"].as_u64().unwrap()as u32);
    for raw in ar(&q["actions"]){
        let k=locate(&f,raw.as_u64().unwrap()as usize).ok_or("illegal")?;
        f=d.step(&f,k).map_err(|x|format!("{x:?}"))?
    }
    assert!(Environment::take_assists().is_empty());
    let v=f.view();
    assert_eq!(v.run.act,int(&q["act"])as u8);
    assert_eq!(d.environment().encounter().unwrap().0,txt(&q["enc"]));
    assert_eq!(v.combat.unwrap().hp,int(&q["hp"]));
    if !eligible(&f){return Err("rule".into())}
    clean(&d)?;
    let mut runs=vec![];
    for id in ar(&q["ids"]){
        let ticket=id.as_u64().unwrap();
        let mut pair=vec![];
        for z in ar(&q["arms"]){
            let mut h=if ticket==0{d.clone()}else{Driver::from_environment(d.environment().paired_world(ticket))};
            let root=h.observe();
            assert_eq!(root.view().combat,v.combat);
            let g=battle5(h,root,int(&z[0]),z[1]==true);
            pair.push(g.unwrap_or_else(|s|json!({"error":s})))
        }
        runs.push(pair)
    }
    Ok(json!({"runs":runs,"entry":view(&d,&f)}))
}
