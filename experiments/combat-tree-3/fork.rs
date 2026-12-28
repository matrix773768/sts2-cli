use serde_json::Value as V;
use sts2_core::{REP12_SPECULATIVE as spec,REP12_OPEN as open,combat_loop::REP9B_PRE_DRAW as tap};
include!("nativefacts.rs");
thread_local!{
    static SNAP3:std::cell::RefCell<Option<(spire_engine::public::Board,V)>>=const{std::cell::RefCell::new(None)};
}
fn cut3(s:&sts2_core::CombatState,n:i32,_:bool){
    if n == -12 {
        let b=spire_engine::public::board(s);
        assert!(b.phase=="PlayerTurnStart" && b.terminal.is_none() && b.hp>0);
        SNAP3.with(|slot| *slot.borrow_mut()=Some((b,memory(s,-1))));
        if spec.with(|v|v.get()){std::panic::resume_unwind(Box::new("t3-cut"))}
    }
}
fn take3()->Option<(spire_engine::public::Board,V)>{SNAP3.with(|slot|slot.borrow_mut().take())}
fn expand3(d:&Driver,i:usize,script:&[Value],out:&mut Vec<Driver>,reader:&[crate::online5::Reader5],audit:bool)->V{
    use sts2_core::{Request3,SCRIPT3};
    let mut t=d.clone();
    let f=t.observe();
    let Some(j)=f.native_index(i)else{return json!({"err":"index"})};
    let b=f.view().combat.unwrap();
    let (source,tgt)=match f.view().menu[j] {
        RunAction::EndTurn=>("end",None),
        RunAction::PlayCard{hand_idx,target}=>(&b.hand[hand_idx].kind[..],target),
        RunAction::DrinkPotion{potion_slot,target}=>(&b.potions[potion_slot][..],target),
        _=>("choice",None)
    };
    assert!(take3().is_none());
    SCRIPT3.with(|x|*x.borrow_mut()=script.iter().rev().map(|k|k.as_u64().unwrap()as usize).collect());
    assert!(!spec.with(|v|v.replace(true)));open.with(|v|v.set(true));tap.with(|v|v.set(Some(cut3)));
    tr::clear();tr::set_armed(true);
    let ret=std::panic::catch_unwind(std::panic::AssertUnwindSafe(||t.step(&f,i)));
    tr::set_armed(false);spec.with(|v|v.set(false));open.with(|v|v.set(false));tap.with(|v|v.set(None));
    assert_eq!(tr::dropped(),0);
    sts2_core::REP12_KNOWN.with(|v|v.set(0));
    let events:Vec<_>=tr::take().iter().filter(|e|e.target_id=="rep9d_hp").map(|e|(e.hp_before,e.hp_after)).collect();
    assert!(SCRIPT3.with(|x|x.borrow().is_empty()));
    let mut ans=match ret{
        Ok(Ok(n))=>{
            let mut a=view(&t,&n);
            if a["board"].is_object(){a["cursor"]=json!(out.len());out.push(t);}
            a
        }
        Ok(Err(e))=>json!({"err":format!("step-{e:?}")}),
        Err(x)=>{
            if let Some(k)=x.downcast_ref::<sts2_core::OpenSettled>(){
                json!({"settled":k.0})
            }else if let Some(r)=x.downcast_ref::<Request3>(){
                let mut law=vec![];
                let mut why="intent";
                match r{
                    Request3::Draw(u)=>{
                        why="draw";
                        let s=t.environment().cd_native().combat.as_ref().unwrap();
                        let mut bag=std::collections::BTreeMap::new();
                        for(j,&id)in u.iter().enumerate(){
                            let card=spire_engine::public::card(s,id);
                            let z=bag.entry(card).or_insert((0usize,j));z.0+=1;
                        }
                        for(c,(n,k))in bag{law.push(json!([n,u.len(),k,c]))}
                    },
                    Request3::Weights(v,den)=>for(j,&n)in v.iter().enumerate(){if n>0{law.push(json!([n,den,j,j]))}},
                    Request3::Int(n)=>{
                        if *n>64{return json!({"err":"wide-int"})}
                        why="integer";
                        for j in 0..*n{law.push(json!([1,n,j,j]))}
                    }
                }
                return json!({"law":law,"kind":why})
            }else{match x.downcast_ref::<&str>(){
                Some(&"t3-cut")=>{
                    let (b,mem)=take3().unwrap();
                    let board=json!(b);
                    let z=native_facts(&board,&mem,"start",source,tgt.map_or(-1,|j|j as i32));
                    let m:Vec<_>=reader.iter().map(|q|q.predict(&z,true,false)).collect();
                    let mut a=json!({"marker":-12,"board":board,"m":m});
                    if audit{a["mem"]=mem;a["src"]=json!([source,tgt])}
                    a
                },
                Some(&"rep12-chance")=>json!({"err":"other-rng"}),
                _=>std::panic::resume_unwind(x)
            }}
        }
    };
    ans["paid"]=json!(events);
    ans
}
fn handle3(q:&V,arena:&mut Vec<Driver>,d:&Driver,reader:&[crate::online5::Reader5])->V{
    if q["fork"]=="begin" {
        arena.clear();
        let mut x=Driver::from_environment(d.environment().search_copy(381391));
        let frame=x.observe();
        let a=if q["audit"]==true{view(&x,&frame)}else{V::Null};
        arena.push(x);
        return a
    }
    let id=q["fork"].as_u64().unwrap()as usize;
    let base=arena[id].clone();
    let i=q["i"].as_u64().unwrap()as usize;
    expand3(&base,i,q["script"].as_array().unwrap(),arena,reader,q["audit"]==true)
}
