// Restricted certificate for a concrete observed successor. No draw lookahead,
// potions or unresolved information in a committed sequence. A failure means
// no such witness with at most d card plays, never that the fight is lost.
pub fn cert_ss(mut p:Position,inspect:bool,d:usize)->V{
    fn walk(p:&Position,d:usize,w:&mut Work,nodes:&mut Vec<V>,parent:usize){
        let b=board(&p.s);
        let mut count=BTreeMap::new();
        for u in menu(&p.s){
            let Action::PlayCard{hand_idx,target}=u.run else{continue};
            let a=&b.hand[hand_idx];
            let key=(&a.kind,a.level,a.cost,target);
            let ord=count.entry(key).or_insert(0usize);
            let token=format!("{}:{}:{}:{}:{}",a.kind,a.level,a.cost,target.map_or(-1,|v|v as i32),*ord);
            *ord+=1;
            let e=edge(w,p,&u,None,0.).expect("legal certificate edge");
            let stop=if e.stop.is_some(){"hidden"}
            else if e.pos.s.is_over{if e.pos.s.player_won{"won"}else{"dead"}}
            else if e.pos.s.pending_choice.is_some(){"choice"}else{"next"};
            let next=nodes.len()+1;
            nodes.push(json!([parent,u.index,token,stop,e.pos.spent]));
            if d>1&&stop=="next"{walk(&e.pos,d-1,w,nodes,next)}
        }
    }
    let mut w=Work::default();w.inspect=inspect;
    let mut nodes=vec![];p.spent=0.;
    walk(&p,d,&mut w,&mut nodes,0);
    assert_eq!(nodes.len()as u64,w.math+w.general);
    json!(nodes)
}
