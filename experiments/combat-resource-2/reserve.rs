// Replan up to the next reveal. Only deterministic card plays can precede
// the draw. Neither a hidden target nor a stored hand index is rebound.
use spire_engine::public::{Board as Board2,CardFact as Card2};
fn count2(x:&Value,k:&str,alt:usize)->usize{x[k].as_u64().map_or(alt,|j|j as usize)}
fn sign2(v:View,i:usize)->String{
    let b=v.combat.unwrap();
    match v.menu[i]{
        PlayCard{hand_idx,target}=>{
            let c=&b.hand[hand_idx];
            format!("{}+{}@{}->{:?}",c.kind,c.level,c.cost,target)
        }
        a=>format!("{a:?}")
    }
}
fn legal2(v:View)->Vec<usize>{
    let b=v.combat.unwrap();let mut list=vec![];let mut seen=vec![];
    if b.choice.is_some(){return list}
    for (i,&a) in v.menu.iter().enumerate(){
        let PlayCard{hand_idx,target}=a else{continue};
        let c=&b.hand[hand_idx];
        if v.masked==Some(i)||c.cost<0||c.base_cost<0||c.cost>b.energy||seen.contains(&(c,target)){continue}
        seen.push((c,target));list.push(i);
    }
    list
}
fn worth(b:&Board2)->i32{
    let mut left=0;let mut loss=0;let mut count=0;
    for x in &b.enemies{
        if x.hp>0{left+=x.hp+x.block;count+=1;
            if let Some((d,m))=x.attack{loss+=d.max(0)*m as i32}
        }
    }
    // Integer ordering scale only. No fabricated HP passes to a quote.
    b.hp*4-4*(loss-b.block).max(0)-left-count*10
}
fn event2(c:&str)->bool{
    matches!(c,"PommelStrike"|"ShrugItOff"|"BattleTrance"|"Offering"|"Dropkick"|"Warcry"|
        "BurningPact"|"DarkEmbrace"|"Finesse"|"FlashOfSteel"|"QuickSlash"|"Violence"|
        "Impatience"|"MasterOfStrategy"|"Bloodletting"|"FightMe"|"Prepare"|"Acrobatics")
}
fn facts(v:View<'_>,a:usize)->(&Card2,Option<usize>){
    let PlayCard{hand_idx,target}=v.menu[a]else{unreachable!()};
    (&v.combat.unwrap().hand[hand_idx],target.map(|x|x as usize))
}
enum Edge {Go(Frame),Draw,Stop}
fn safe2(d:&mut Driver,f:&Frame,a:usize)->Edge{
    // Use the same native open barriers as the W-safe generator.
    sts2_core::combat_loop::REP9B_PRE_DRAW.with(|v|v.set(Some(planning_boundary)));
    sts2_core::REP12_OPEN.with(|v|assert!(!v.replace(true)));
    sts2_core::REP12_SPECULATIVE.with(|v|assert!(!v.replace(true)));
    let result=std::panic::catch_unwind(std::panic::AssertUnwindSafe(||advance(d,f,a)));
    sts2_core::REP12_SPECULATIVE.with(|v|v.set(false));
    sts2_core::REP12_OPEN.with(|v|v.set(false));
    sts2_core::combat_loop::REP9B_PRE_DRAW.with(|v|v.set(None));
    let known=sts2_core::REP12_KNOWN.with(|v|v.replace(0));
    match result{
        Err(e)=>{
            match e.downcast_ref::<&str>().copied(){
                Some("rep12-draw")=>Edge::Draw,
                Some("rep12-c")=>{PLAN_C.with(|v|v.borrow_mut().take());Edge::Stop}
                _=>Edge::Stop
            }
        }
        Ok(Some(t))=>{
            let Some(y)=t.view().combat else{return Edge::Stop};
            if d.environment().outcome().is_some()||y.choice.is_some()||y.turn!=f.view().combat.unwrap().turn{Edge::Stop}
            else if known>0{Edge::Draw}else{Edge::Go(t)}
        }
        _=>Edge::Stop
    }
}
fn board2(root:&Driver,v:View,seed:u64)->(Driver,Frame){
    let mut d=Driver::from_environment(root.environment().paired_world(seed));
    let f=d.observe();let y=f.view();
    assert!(y.combat==v.combat&&y.menu==v.menu&&y.masked==v.masked&&y.run.deck==v.run.deck);
    (d,f)
}
fn key2(salt:u64,k:usize,domain:u64)->u64{
    mix((salt^domain).wrapping_add((k as u64+1).wrapping_mul(0x9e3779b97f4a7c15)))
}
fn play2(root:&Driver,v:View,seed:u64,path:&[usize])->Option<(Driver,Frame)>{
    let(mut d,mut f)=board2(root,v,seed);
    for &a in path{f=advance(&mut d,&f,a)?;}
    if f.view().combat?.choice.is_some()||d.environment().outcome().is_some(){return None}
    Some((d,f))
}
struct Item2{
    path:Vec<usize>, words:Vec<String>, charge:Vec<i32>, left:i32, score:i32, old:bool, covered:bool,
    tail:Card2, tgt:Option<(usize,String,i32)>,shape:Value
}
fn form(v:View)->Value{
    let b=v.combat.unwrap();
    json!([b.hp,b.block,b.energy,b.hand.iter().map(|x|(&x.kind,x.level)).collect::<Vec<_>>(),
        b.enemies.iter().map(|e|(&e.kind,e.hp,e.block)).collect::<Vec<_>>()])
}
fn makepool(root:&Driver,v:View,plans:&[Plan],best:usize,choices:&[Value],salt:u64,limit:usize)
 ->(Vec<Item2>,usize,usize){
    let mut old:Vec<_>=plans.iter().map(|p|p.path.clone()).collect();
    for y in choices{
        let x:Vec<usize>=serde_json::from_value(y["actions"].clone()).unwrap();
        old.push(x);
    }
    let initial=worth(v.combat.unwrap());
    let mut nodes=0;let mut stopped=0;let mut pool=vec![];
    // Non-deferred copies deliberately catch all draws as generic chance.
    // Only the prefix explorer uses the engine's open, deferred draw view.
    let mut d=Driver::from_environment(root.environment().search_copy(key2(salt,0,0)));
    let f=d.observe();let y=f.view();
    assert!(y.combat==v.combat&&y.menu==v.menu&&y.masked==v.masked&&y.run.deck==v.run.deck);
    let mut q=std::collections::VecDeque::new();
    q.push_back((d,f,Vec::<usize>::new(),Vec::<String>::new(),Vec::<i32>::new()));
    while let Some((from,frame,path,words,bills))=q.pop_front(){
        let z=frame.view();let b=z.combat.unwrap();
        let mut legal=legal2(z);
        legal.sort_by_key(|&i|(
            !(plans[best].path.starts_with(&path)&&plans[best].path.get(path.len())==Some(&i)),
            !event2(&facts(z,i).0.kind),i));
        for i in legal{
            if nodes>=limit{break}
            let (c,target)=facts(z,i);
            let mut branch=from.clone();nodes+=1;
            let next=safe2(&mut branch,&frame,i);
            let mut p=path.clone();p.push(i);
            let mut seq=words.clone();seq.push(sign2(z,i));
            let mut spent=bills.clone();spent.push(c.cost);
            match next{
                Edge::Draw=>{
                    let on=old.contains(&p);let covered=old.iter().any(|x|x.starts_with(&p));
                    pool.push(Item2{path:p,words:seq,charge:spent,left:b.energy-c.cost,score:worth(b)-initial,
                      old:on,covered,tail:c.clone(),tgt:target.map(|t|(t,b.enemies[t].kind.clone(),b.enemies[t].max_hp)),shape:form(z)});
                }
                Edge::Go(y)=>{
                    if p.len()<4{q.push_back((branch,y,p,seq,spent))}
                }
                Edge::Stop=>stopped+=1,
            }
        }
        if nodes>=limit||path.is_empty()&&pool.is_empty(){break}
    }
    (pool,nodes,stopped)
}
fn fits(d:&Driver,route:&[String])->bool{
    let mut t=d.clone();let mut f=t.observe();
    for a in route{
        let Some(i)=legal2(f.view()).into_iter().find(|&i|sign2(f.view(),i)==*a)else{return false};
        let Edge::Go(next)=safe2(&mut t,&f,i)else{return false};
        f=next;
    }
    true
}
fn comb2(d:&Driver,plus:i32,cap:usize)->Value{
    let mut start=Driver::from_environment(d.environment().isolated_probe(plus));
    let f=start.observe();let origin=worth(f.view().combat.unwrap());
    let mut best=0;let mut route=vec![];let mut price=vec![];let mut edges=0;
    let mut queue=std::collections::VecDeque::new();
    queue.push_back((start,f,Vec::<String>::new(),Vec::<i32>::new()));
    while let Some((from,x,words,cost))=queue.pop_front(){
        let z=x.view();
        for i in legal2(z){
            if edges>=cap{break}
            let mut t=from.clone();edges+=1;
            let Edge::Go(y)=safe2(&mut t,&x,i)else{continue};
            let mut a=words.clone();a.push(sign2(z,i));
            let mut bill=cost.clone();bill.push(facts(z,i).0.cost);
            let merit=worth(y.view().combat.unwrap())-origin;
            if merit>best{best=merit;route=a.clone();price=bill.clone()}
            if a.len()<3{queue.push_back((t,y,a,bill))}
        }
        if edges>=cap{break}
    }
    json!({"value":best,"word":route,"bill":price,"edges":edges,"fits":plus==0||fits(d,&route)})
}
fn demand2(root:&Driver,v:View,p:&Item2,salt:u64,n:usize,max:usize)->(Vec<Value>,[i64;3]){
    let mut trace=vec![];let mut totals=[0;3];
    for k in 0..n{
        let Some((d,f))=play2(root,v,key2(salt,k,0),&p.path) else{trace.push(Value::Null);continue};
        let b=f.view().combat.unwrap();let mut options=vec![];
        for j in 0..=max{
            let mut t=comb2(&d,j as i32,24);
            if j>0{
                let old:&Value=&options[j-1];
                // Preserve the less expensive option if enumeration was cut.
                if old["value"].as_i64()>=t["value"].as_i64()||t["fits"]==true{
                    let e=t["edges"].clone();t=old.clone();t["edges"]=e
                }
            }
            totals[j]+=t["value"].as_i64().unwrap();
            options.push(t)
        }
        trace.push(json!({"energy":b.energy,"probe":options,"hand":b.hand.iter().map(|c|&c.kind).collect::<Vec<_>>() }));
    }
    let base=totals[0];for t in &mut totals{*t-=base}
    (trace,totals)
}
