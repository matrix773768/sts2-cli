// Count real C boundaries independently of how many actions were taken.
// All simulation results stay off the real command queue.
use spire_engine::entity_input::Frame as SimFrame;
thread_local! {
    static SEVEN_BOUND:RefCell<(usize,usize,Option<spire_engine::public::Board>)>=
        const { RefCell::new((0,0,None)) };
}
fn boundary7(s:&sts2_core::CombatState,mark:i32,_:bool){
    if mark!= -12{return}
    SEVEN_BOUND.with_borrow_mut(|t| {
        t.0+=1;
        if t.0==t.1 {t.2=Some(spire_engine::public::boundary_board(s));}
    });
}
#[derive(Clone,Copy)]
struct Run7{depth:usize,cap:usize,policy:usize,full:bool,detail:usize}
fn outcomes7(mut d:Driver,mut frame:SimFrame,word:&[usize],job:Run7)->Value{
    let mut path=Vec::new();let mut taped=Vec::new();
    let mut trace=vec![];let mut potions=0;
    let mut turn=frame.view().combat.unwrap().turn;
    por::forget();
    SEVEN_BOUND.with_borrow_mut(|t|*t=(0,job.depth,None));
    for i in 0..job.cap {
        let v=frame.view();
        let b=v.combat.unwrap();
        if b.turn!=turn{turn=b.turn;path.clear();por::forget();}
        let a=if i<word.len(){word[i]}else{
            let order=match job.policy{
                0=>por::rank(v,6,&[]),
                1=>por::rank(v,6,&path),
                _=>panic!("unknown continuation")
            };
            let Some(&i)=order.first()else{return json!({"error":"no continuation","n":i})};
            i
        };
        if i==0 && job.policy>0{por::pin(v,a,true)}
        assert!(a<v.menu.len()&&v.masked!=Some(a));
        let index=a-usize::from(v.masked.is_some_and(|m|m<a));
        assert_eq!(frame.native_index(index),Some(a));
        if matches!(v.menu[a],DrinkPotion{..}){potions+=1;}
        if job.detail>0{taped.push(a)}
        if job.detail>=2{
            trace.push(json!([b.turn,b.hp,b.block,b.energy,b.hand.len(),incoming(v),audit_binding(v,a),
                b.enemies.iter().map(|e|[e.hp,e.block]).collect::<Vec<_>>()]));
        }
        if job.depth>0{sts2_core::combat_loop::REP9B_PRE_DRAW.with(|t|t.set(Some(boundary7)));}
        let result=if job.full{d.step(&frame,index)}else{d.vstep(&frame,index)};
        if job.depth>0{sts2_core::combat_loop::REP9B_PRE_DRAW.with(|t|t.set(None));}
        let Ok(next)=result else{return json!({"error":"step","n":i})};
        let v=next.view();
        let ended=v.combat.is_none()||d.environment().outcome().is_some();
        let bound=if job.depth>0{SEVEN_BOUND.with_borrow_mut(|t|t.2.take())}else{None};
        if ended || bound.is_some(){
            assert!(i+1>=word.len());
            let terminal=ended.then(||if d.environment().outcome()==Some(Outcome::Death){0}else{hp(v)});
            let mut response=json!({"n":i+1,"hp":terminal,"used":potions});
            if let Some(c)=bound{
                if terminal.is_none() || job.detail>0{response["bound"]=json!(c)}
                response["c_hp"]=json!(c.hp);
                if let Some(b)=v.combat{response["next_hp"]=json!(b.hp);}
            }
            if job.detail>0{response["tape"]=json!(taped);}
            if job.detail>=2{response["trace"]=json!(trace);}
            return response
        }
        path.push(a);frame=next;
    }
    json!({"error":"cap","n":job.cap})
}
fn batch7(root:&Driver,v:View,words:&[Vec<usize>],job:&Value)->Value{
    let num=|k:&str|job[k].as_u64().unwrap()as usize;
    let run=Run7{depth:num("depth"),cap:num("cap"),policy:num("policy"),full:job["full"]==true,detail:num("detail")};
    assert!(run.cap<=384&&run.cap>0&&run.depth<=16);
    let keys=job["keys"].as_array().unwrap();
    let indexes:Vec<usize>=serde_json::from_value(job["indices"].clone()).unwrap();
    assert!(keys.len()<=256&&!indexes.is_empty()&&indexes.len()<=16);
    let mut columns=vec![];let mut copies=0;
    let mut setup_ns=0u64;let mut clone_ns=0u64;
    let t=Instant::now();
    for item in keys{
        let start=Instant::now();
        let mut world=root.environment().paired_world(item[0].as_u64().unwrap());
        if let Some(k)=item[1].as_u64(){
            let n:usize=v.combat.unwrap().bag.iter().map(|x|x.1).sum();
            assert!(n<=4);
            world.f6_permutation(n,k as usize);
        }
        let mut d=Driver::from_environment(world);
        let f=d.observe();
        assert!(f.view().combat==v.combat&&f.view().menu==v.menu&&f.view().masked==v.masked);
        setup_ns+=por::ns(start);
        let mut column=Vec::new();
        for &idx in &indexes {
            let before=Instant::now();
            let (trial,frame)=(d.clone(),f.clone());
            clone_ns+=por::ns(before);copies+=1;
            column.push(outcomes7(trial,frame,&words[idx],run));
        }
        por::forget();
        columns.push(column);
    }
    json!({"type":"step7","columns":columns,"measure":[keys.len(),copies,setup_ns,clone_ns,por::ns(t)]})
}
fn calculate7(d:&Driver,v:View,log:&Value,words:&[Vec<usize>],offer:&Value,receipt:&mut Value)->usize{
    for word in words {
        assert!(!word.is_empty());
        for event in log["prefixes"].as_array().unwrap(){
            if let (Some(pre),Some(action))=(event["prefix"].as_array(),event["reveal_action"].as_u64()){
                if word.len()>pre.len()+1 && word[pre.len()]as u64==action{
                    assert_ne!(json!(&word[..pre.len()]),event["prefix"],"reveal boundary")
                }
            }
        }
    }
    let mut order=offer["request"].clone();
    let mut costs=Vec::new();
    let mut fin=offer["done"].clone();
    let mut rounds=0;
    while !order.is_null(){
        assert!(rounds<12);rounds+=1;
        let mut q=batch7(d,v,words,&order);
        if order["depth"].as_u64()!=Some(0){q["deck"]=json!(v.run.deck);}
        let begin=Instant::now();
        let meter=q["measure"].clone();
        let ans=ask(q);
        costs.push(json!([meter,por::ns(begin)]));
        order=ans["request"].clone();
        fin=ans["done"].clone();
    }
    let best=fin["pick"].as_u64().expect("missing decision")as usize;
    assert!(best<words.len());
    receipt["network7"]=json!(costs);receipt["result7"]=fin;
    best
}
