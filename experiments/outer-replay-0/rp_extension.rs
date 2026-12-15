// Included in the research-only milestone module. Never passed to combat inference.
pub fn offers(frame: &Frame) -> Value {
    let r = frame.view().run;
    json!({"event":r.event,"options":r.options,"shop":r.shop,"rest":r.rest_options})
}

pub fn extra(frame: &Frame, base: usize) -> Option<Value> {
    use RunAction::*;
    let v=frame.view();
    let group = |a:&RunAction| match a {
        ShopBuyCard{..}|ShopBuyRelic{..}|ShopBuyPotion{..}|ShopRemoveCard{..}|LeaveShop => "shop",
        EventChoice{..} => "event",
        PickBossRelic{..} => "boss_relic",
        _ => ""
    };
    let kind=group(&v.menu[base]);
    if kind.is_empty() {return None;}
    let candidates:Vec<_>=v.menu.iter().enumerate()
        .filter(|(i,a)|v.masked!=Some(*i) && group(a)==kind)
        .map(|(i,a)|json!({"id":i,"action":format!("{a:?}"),"projection":null,"node":null})).collect();
    if candidates.len()<2 {return None;}
    Some(json!({"kind":kind,"base":base,"candidates":candidates}))
}

fn view(d:&Driver,frame:&Frame)->Value {
    let v=frame.view();
    json!({"phase":v.run.phase,"shop":v.run.shop,"event":v.run.event,"gold":v.run.gold,
           "enc":d.environment().encounter(),"rewards":v.run.rewards,
           "chest":v.offers.chest,"relic":v.offers.relic})
}

// Only immediate legal map edges. No additional inference or alteration of the live driver.
pub fn preview(parent:&Driver, frame:&Frame, menu:&Value)->Value {
    let items=menu["candidates"].as_array().unwrap();
    if items.len()<2 {return Value::Null;}
    let mut out=Vec::new();
    for item in items {
        let raw=item["id"].as_u64().unwrap() as usize;
        let local=(0..frame.view().menu.len()).find(|&i|frame.native_index(i)==Some(raw)).unwrap();
        let mut copy=parent.clone();
        let mut fresh=parent.clone();
        let after=copy.step(frame,local).ok().map(|f|view(&copy,&f));
        let again=fresh.step(frame,local).ok().map(|f|view(&fresh,&f));
        assert_eq!(after,again);
        out.push(json!([raw,after]));
    }
    Value::Array(out)
}
