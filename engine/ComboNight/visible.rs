pub fn night_cards(&self)->Vec<(u32,u8,crate::public::CardFact)> {
    let s=self.rm.combat.as_ref().unwrap();let p=&s.player;
    let mut out=vec![];
    for (zone,ids) in [(0,&p.hand[..]),(1,&p.discard[..]),(2,&p.exhaust[..]),(3,&p.play[..]),(4,&p.pinned_top[..]),(5,&p.pinned_bottom[..])]{
        for &u in ids {
            if zone<4 || p.draw.contains(&u){out.push((u.0.get(),zone,crate::public::card(s,u)));}
        }
    }
    out
}
pub fn night_hand(&self)->Vec<u32>{self.rm.combat.as_ref().unwrap().player.hand.iter().map(|c|c.0.get()).collect()}
pub fn night_enemies(&self)->Vec<u32>{let s=self.rm.combat.as_ref().unwrap();s.enemy_uids.iter().filter(|u|s.creatures.iter().any(|c|c.id.get()==u.get())).map(|u|u.0.get()).collect()}
