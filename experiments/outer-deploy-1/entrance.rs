// Armed for one real outside step only. Planning and conditional branches cannot enter this channel.
thread_local! {
    static OD_MODE:std::cell::Cell<u8>=const{std::cell::Cell::new(0)};
    static OD_ROW:std::cell::RefCell<Option<CdValue>>=const{std::cell::RefCell::new(None)};
}
pub struct OdStop;
pub fn od_begin(cut:bool) {
    assert_eq!(OD_MODE.with(|v|v.replace(if cut{2}else{1})),0);
    assert!(OD_ROW.with(|v|v.borrow().is_none()));
}
pub fn od_take()->Option<CdValue>{
    OD_MODE.with(|v|v.set(0));
    OD_ROW.with(|v|v.borrow_mut().take())
}
pub(crate) fn od_before(r:&sts2_core::runstate::RunState,act:u8){
    let mode=OD_MODE.with(|v|v.get());
    if mode==0{return;}
    assert_eq!(act,r.act_index);
    let mut row=resources(r);
    row["boss"]=cd_json!(r.generated_rooms[act as usize-1].boss_id);
    row["counts"]=cd_json!(r.relics.iter().map(|id|
        (format!("{id:?}"),r.relic_counters.get(id).copied(),r.owns_active_relic(*id))).collect::<Vec<_>>());
    row.as_object_mut().unwrap().remove("counters");
    row["deck"]=cd_json!(r.master_deck.iter().map(|c|
        (format!("{:?}",c.uid),public::CardFact::new(c,c.local_cost().into()))).collect::<Vec<_>>());
    assert!(OD_ROW.with(|v|v.borrow_mut().replace(row)).is_none());
    if mode==2 {std::panic::resume_unwind(Box::new(OdStop));}
}
impl Environment{
    pub fn od_visible(&self)->Option<&'static str>{
        let r=&self.rm.run_state;
        if !(1..=2).contains(&r.act_index)||r.current_act_map.as_ref()?.boss.is_none(){return None}
        r.generated_rooms.get(r.act_index as usize-1).map(|v|v.boss_id)
    }
}
