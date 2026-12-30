// Read-only after the ordinary policy call. Never reachable in the online build.
impl Search2<'_>{
 fn narrative_ss(&self)->serde_json::Value{
    use serde_json::json;
    use crate::kernel9::{Work,edge,menu};
    let pool=self.pool12.as_ref().unwrap();
    let mut w=Work::default();
    let mut nodes=vec![];
    for n in &self.nodes{
        let s=&self.states[n.id].s;
        let k=u64::from_le_bytes(s.x[152..160].try_into().unwrap()) as usize;
        let p=&pool.states[k];let board=crate::board(&p.s);
        let mut paths=vec![];
        for a in &n.acts{
            let f=&pool.fronts[a.f.path as usize];
            let mut curr=p.clone();let mut steps=Vec::new();
            for (j,&id) in f.seq.iter().enumerate(){
                let b=crate::board(&curr.s);
                let moves=menu(&curr.s);
                let m=&moves[id];
                let label=match m.run{
                   crate::Action::PlayCard{hand_idx,target}=>{
                      let c=&b.hand[hand_idx];format!("{}+{}({})->{}",c.kind,c.level,c.cost,target.map_or(-1,|t|t as i32))
                   },
                   crate::Action::DrinkPotion{potion_slot,target}=>format!("{}->{}",crate::por9::potion(&b,potion_slot),target.map_or(-1,|t|t as i32)),
                   other=>format!("{other:?}")
                };
                steps.push(label);
                if j+1<f.seq.len(){
                    let after=edge(&mut w,&curr,m,None,0.).unwrap();
                    assert!(after.stop.is_none()&&!after.pos.s.is_over&&after.pos.s.pending_choice.is_none());
                    curr=after.pos;
                }else{assert!(curr.s==f.before.s&&curr.spent==f.before.spent&&m.index==f.op.index)}
            }
            paths.push(json!([a.f.path as usize,steps,f.seq]));
        }
        let hand=board.hand.iter().map(|c|format!("{}+{}({})",c.kind,c.level,c.cost)).collect::<Vec<_>>();
        nodes.push(json!({"hand":hand,"turn":board.turn,"hp":board.hp,"energy":board.energy,
           "threat":crate::por9::incoming(&board),"stock":p.s.player.draw.len(),
           "waste":board.discard.len(),"paths":paths,"root":n.root,"depth":n.d,
           "edge":if n.d>0{Some(n.parent)}else{None}}));
    }
    json!(nodes)
 }
}
