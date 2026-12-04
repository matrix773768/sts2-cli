pub fn public_follow_ups(&self,board:&crate::public::Board)->Vec<Option<Vec<String>>>{
    use sts2_core::monster_ai::MonsterState::Move;
    let s=self.rm.combat.as_ref().unwrap();
    let creatures=s.enemy_uids.iter().filter_map(|u|s.creatures.iter().find(|c|c.id.get()==u.get()));
    creatures.zip(&board.enemies).map(|(c,public)|{
        let rules=&c.ai.as_ref()?.states;
        let intents=&public.visible_intents;
        if public.hp<=0 || intents.is_empty(){return None;}
        let kinds=|m:&sts2_core::monster_ai::MoveState|m.intents.iter().map(|v|format!("{:?}",v.kind())).collect::<Vec<_>>();
        let mut outcomes=None;
        for state in rules.values(){
            let Move(current)=state else{continue};
            if kinds(current)!=*intents {continue;}
            let Some(Move(next))=rules.get(current.follow_up?) else{return None;};
            let known=kinds(next);
            if outcomes.as_ref().is_some_and(|previous|*previous!=known){return None;}
            outcomes=Some(known);
        }
        outcomes
    }).collect()
}
