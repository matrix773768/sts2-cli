// Added at build time to an isolated copy of the POR combination module.
// A strategic approximation for rollout choices. Never writes a game state.
#[derive(Clone,Debug)]
pub(crate) struct Window {
    pub attack:i32, pub hp:i32, pub front:Vec<(i32,i32)>,
}
pub(crate) fn supply(v:View)->Option<Window>{
    let b=v.combat?;
    if b.choice.is_some() || b.hand.is_empty() {return None}
    let due=(threat(b)-b.block).max(0);
    let mut slots=vec![Vec::<(i32,i32,i32)>::new();b.hand.len()];
    for (i,a) in v.menu.iter().enumerate(){
        if Some(i)==v.masked {continue}
        let PlayCard{hand_idx,target}=*a else{continue};
        let c=&b.hand[hand_idx];
        if c.cost<0||c.cost>b.energy {continue}
        let mut x=Item::default();
        estimate(b,c,&mut x,target,due);
        let damage:i32=x.hit.iter().zip(b.enemies.iter()).map(|(&h,e)|h.saturating_sub(e.block).max(0)).sum();
        let opt=(x.cost,damage.min(500),(x.guard+x.weak).max(0).min(300));
        if !slots[hand_idx].contains(&opt){slots[hand_idx].push(opt)}
    }
    let mut combos=vec![(0i32,0i32,0i32)];
    for actions in slots{
        let n=combos.len();
        for (cost,x,y) in actions {
            for i in 0..n {
                let (e,d,k)=combos[i];if e+cost>b.energy{continue}
                let (ce,cd,ck)=(cost+e,d+x,k+y);
                if !combos.iter().any(|&(en,a,b)|en<=ce&&a>=cd&&b>=ck){
                    combos.push((ce,cd,ck));
                }
            }
        }
        if combos.len()>1200{return None}
    }
    let mut front=Vec::new();
    for (_,x,y) in combos {
        if front.iter().any(|&(a,b)|a>=x&&b>=y){continue}
        front.retain(|&(a,b)|a>x||b>y);
        front.push((x,y))
    }
    front.sort_unstable();
    Some(Window{attack:due,hp:b.enemies.iter().map(|e|e.hp.max(0)).sum(),front})
}
#[derive(Default)]
pub(crate) struct Prices {
    pub start:u32,
    pub curves:Vec<Vec<i32>>,
    pub scale:i32,
    pub count:usize,
    pub raised:usize,
    pub lowered:usize,
}
thread_local!{
    static FORECAST:std::cell::RefCell<Option<Prices>>=const{std::cell::RefCell::new(None)};
}
pub(crate) fn install(schedule:Option<Prices>)->Option<Prices>{
    FORECAST.with(|slot|slot.replace(schedule))
}
fn trade(b:&Board,dmg:i32,base:i32)->i32{
    FORECAST.with(|cell|{
        let mut book=cell.borrow_mut();
        let Some(book)=book.as_mut()else{return base};
        let Some(curve)=book.curves.get(b.turn.saturating_sub(book.start)as usize)else{return base};
        let hp=b.enemies.iter().map(|e|e.hp.max(0)).sum::<i32>();
        if hp<=0||dmg<=0||hp as usize>=curve.len(){return base}
        let extra=curve[hp as usize]-curve[(hp-dmg).max(0)as usize];
        let adjusted=extra.clamp(0,(dmg*18).max(16));
        book.count+=1;
        if adjusted>base{book.raised+=1}
        if adjusted<base{book.lowered+=1}
        base+(adjusted-base)*book.scale/100
    })
}
