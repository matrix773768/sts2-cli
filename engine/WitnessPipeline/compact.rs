fn pack_witness(row: &mut Value) {
    use std::collections::HashMap;
    fn intern(slot: &mut Value, dict: &mut Vec<Value>, ids: &mut HashMap<Value,usize>) {
        let value = std::mem::take(slot);
        let id = *ids.entry(value).or_insert_with_key(|value| {
            let id = dict.len();
            dict.push(value.clone());
            id
        });
        *slot = Value::from(id);
    }
    fn board(value: &mut Value, cards: &mut Vec<Value>, ids: &mut HashMap<Value,usize>) {
        for zone in ["hand","discard","exhaust","play","top","bottom"] {
            for card in value[zone].as_array_mut().unwrap() { intern(card,cards,ids); }
        }
        for pair in value["bag"].as_array_mut().unwrap() { intern(&mut pair[0],cards,ids); }
    }
    let (mut cards,mut card_ids) = (Vec::new(),HashMap::new());
    let (mut menus,mut menu_ids) = (Vec::new(),HashMap::new());
    for step in row["detail"].as_array_mut().unwrap() {
        board(&mut step["board"],&mut cards,&mut card_ids);
        for key in ["menu","full_menu"] { intern(&mut step[key],&mut menus,&mut menu_ids); }
    }
    for edge in row["boundaries"].as_array_mut().unwrap() {
        board(&mut edge[1]["board"],&mut cards,&mut card_ids);
    }
    row["cards"] = Value::Array(cards);
    row["menus"] = Value::Array(menus);
}
