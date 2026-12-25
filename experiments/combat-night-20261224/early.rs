
// n11, m28+ move-only menu envelope. No changes to card-table insertion,
// condition samples, replacement, or scoring. m29+ tests the same original
// native state equality earlier, within a visible coarse bin. Shadow m30
// instantiates every board and compares the reference decision as well.
#[derive(Default)]
pub(super) struct Repeated {
    by:std::collections::HashMap<u64,Vec<usize>>,pub hits:usize,tests:usize,
}
impl Repeated{
    pub(super) fn before(&mut self,s:&sts2_core::CombatState,stored:&[Option<sts2_core::CombatState>])->Option<usize>{
        let p=&s.player;
        let mut u=(p.current_hp as u64).wrapping_mul(929)+p.hand.len() as u64;
        for n in [p.block as u64,p.energy as u64,p.exhaust.len() as u64,p.discard.len() as u64,p.potions.len() as u64]{
            u=u.rotate_left(9)^n;
        }
        for eid in &s.enemy_uids{
            if let Some(e)=s.creatures.iter().find(|c|c.id.get()==eid.get()){
                u=u.wrapping_mul(1021)^(e.current_hp as u64).rotate_left(8)^e.block as u64;
            }
        }
        let group=self.by.entry(u).or_default();
        for &idx in group.iter(){
            self.tests+=1;
            if stored[idx].as_ref()==Some(s){self.hits+=1;return Some(idx)}
        }
        group.push(stored.len());None
    }
    pub(super) fn counters(&self)->[usize;3]{[self.tests,self.hits,self.by.len()]}
}
pub(super) fn moved(actions:Vec<usize>,value:Value,rank:usize,reference:bool)->Value{
    let mut x=json!({"actions":actions,"rank":rank,"reference":reference});
    x["end"]=value;x
}
