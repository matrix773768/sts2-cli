// Reconstruct the wire from native RunState. A code disambiguates two equal
// native cards (offered upgraded vs upgraded at the camp); verify its POD first.
fn extract(s:&RunState,ids:&[usize],db:&[Card])->Entry{
    assert_eq!(s.game_version,VER);
    assert_eq!(s.master_deck.len(),ids.len());
    let template=wire(s.act_index,s.gold,&[]);
    let room=if s.act_index==1{encounters::act1_overgrowth::find(&template.boss)}else{encounters::act2_hive::find(&template.boss)}.unwrap();
    assert_eq!(s.act_floor,if s.act_index==1{15}else{14});
    let mut deck=Vec::new();
    for (actual,code) in s.master_deck.iter().zip(ids) {
        let mut check=db[*code];
        check.uid=actual.uid;
        assert_eq!(*actual,check);
        deck.push((actual.uid.get(),*code));
    }
    Entry{act:s.act_index,floor:s.total_floor,region:template.region,boss:room.id.into(),
        character:format!("{:?}",s.character_id),asc:s.ascension_level,hp:s.current_hp,cap:s.max_hp,
        relics:s.relics.iter().map(|x|format!("{x:?}")).collect(),
        potions:s.potions.iter().map(|x|format!("{x:?}")).collect(),
        slots:s.max_potion_slots,gold:s.gold,deck}
}
