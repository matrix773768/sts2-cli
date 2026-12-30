// Local witness panel. Only publish transitions obtained before an unresolved
// choice. "start" is the -12 hook at entry to start_player_turn, before draw.
// No target hand may borrow a transition even from an identical source card.
pub fn local_ss(mut pos:Position,inspect:bool,limit:usize)->V {
    if pos.s.is_over{return json!({"terminal":true,"win":pos.s.player_won})}
    fn enumerate(p:&Position,left:usize,parent:usize,work:&mut Work,all:&mut Vec<V>){
        let b=board(&p.s);
        let ops=menu(&p.s);
        let mut addr=BTreeMap::new();
        for q in ops{
            let (key,rate)=match q.run{
                Action::EndTurn=>("end".to_string(),1000000),
                Action::PlayCard{hand_idx,target} if left>0=>{
                    let a=&b.hand[hand_idx];
                    let k=addr.entry((&a.kind,a.level,a.cost,target)).or_insert(0usize);
                    let name=format!("{}:{}:{}:{}:{}",a.kind,a.level,a.cost,target.map_or(-1,|v|v as i32),*k);
                    *k+=1;
                    let deficit=(por9::incoming(&b)-b.block).max(0);
                    let v=por9::hit(a,&b,None).max(0);
                    let gain=if a.block<=0{0}else{(a.block+por9::power(&b.powers,"Dexterity")).max(0)};
                    // Only a deterministic order for limited search. Neither
                    // gain nor damage here is used as evidence of survival.
                    let lethal=if v>0&&v>=por9::hp(&b){100000}else{0};
                    (name,lethal+100*gain.min(deficit)+v*2-a.cost)
                },
                _=>continue
            };
            let t=edge(work,p,&q,None,0.).expect("deterministic local rule probe");
            let sub=&t.pos;
            let end=match t.stop{
                Some("start")=>{assert!(!sub.s.is_over&&hp(sub)>0);"safe"},
                Some("draw")=>"draw",
                Some("random")=>"random",
                Some(_)=>unreachable!(),
                None if sub.s.is_over=>if sub.s.player_won{"win"}else{"dead"},
                None if sub.s.pending_choice.is_some()=>"choice",
                None if matches!(q.run,Action::EndTurn)=>"boundary",
                None=>"next"
            };
            let id=all.len()+1;
            all.push(json!([parent,q.index,key,rate,end,sub.spent,hp(sub)]));
            if end=="next"{enumerate(sub,left-1,id,work,all)}
        }
    }
    assert!((1..=4).contains(&limit));
    pos.spent=0.;
    let mut w=Work::default();w.inspect=inspect;
    let mut all=vec![];
    enumerate(&pos,limit,0,&mut w,&mut all);
    assert_eq!(w.math+w.general,all.len()as u64);
    json!({"terminal":false,"rows":all,"pub":pub_ss(&pos),"work":w.receipt()})
}
