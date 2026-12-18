// Private event channel in a replay-only core. Never linked to the policy or proof.
thread_local! {
    static CD1:std::cell::RefCell<Vec<String>>=const{std::cell::RefCell::new(Vec::new())};
}
pub fn cd1_push(s:String){ CD1.with(|v|v.borrow_mut().push(s)); }
pub fn cd1_take()->Vec<String>{CD1.with(|v|std::mem::take(&mut *v.borrow_mut()))}
pub fn cd1_uid(s:&CombatState,uid:Option<CardUid>)->String{
    if let Some(u)=uid {
        let c=&s.cards[(u.get()-1) as usize];
        let p=s.deck_link.and_then(|d|d.deck_index_of(u)).map(|i|i as i32).unwrap_or(-1);
        format!("{:?} {} {}",c.card_id,u.get(),p)
    }else{"- 0 -1".into()}
}
