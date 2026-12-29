//! Public countdown. Proposals, cheap continuation and unresolved risk have distinct switches.
//! All effects and cost increases are executed by the unchanged native engine.
use super::*;
use tactics8::*;
pub fn left(b:&Board)->i32{
    b.enemies.iter().filter(|e|e.hp>0).map(|e|power(&e.powers,"Sandpit")).max().unwrap_or(0)
}
pub fn offer(f:&Frame)->Option<usize>{
    let v=f.view();let b=v.combat.unwrap();
    if left(b)==0{return None}
    v.menu.iter().enumerate().filter_map(|(j,&op)|{
        if Some(j)==v.masked{return None}
        match op{
            Action::PlayCard{hand_idx,..}if b.hand[hand_idx].kind=="FranticEscape"=>Some((b.hand[hand_idx].cost,j)),
            _=>None
        }
    }).min().map(|(_,j)|j)
}
// Only for beam ordering. A real native kill always keeps its ordinary terminal price.
pub fn ordering(b:&Board)->f64{
    let k=left(b);
    let depth=(hp(b)as f64/65.).clamp(0.15,1.);
    match k{
        1=>95.,
        2=>22.*depth,
        3=>10.*depth,
        4=>3.*depth,
        _=>0.
    }
}
pub fn forecast(f:&Frame)->Option<usize>{
    let v=f.view();let b=v.combat.unwrap();let k=left(b);
    if k==0||k>3{return None}
    let j=offer(f)?;
    let foe=b.enemies.iter().find(|e|e.hp>0);
    // If a single legal hit appears sufficient, allow the normal continuation to act.
    let lethal=v.menu.iter().enumerate().any(|(i,a)|{
        if v.masked==Some(i){return false}
        if let Action::PlayCard{hand_idx,..}=*a{
            let card=&b.hand[hand_idx];
            card.card_type=="Attack"&&hit(card,b,foe)>=hp(b)+foe.map_or(0,|e|e.block)
        }else{false}
    });
    if lethal{return None}
    let left=hp(b);
    if k==1 || k==2&&left>24&&incoming(b)<b.hp || k==3&&left>78&&incoming(b)+7<b.hp{return Some(j)}
    None
}
fn useful(c:&spire_engine::public::CardFact,energy:i32)->bool{c.kind=="FranticEscape"&&c.cost<=energy}
// Probability under the restricted model of a fixed number of ordinary five-card draws,
// no further draw effects, no interruption, and no reshuffle. It only informs a heuristic price.
fn miss(b:&Board,k:i32)->f64{
    if b.hand.iter().any(|c|useful(c,b.energy)){return 0.}
    let mut left=(5*(k-1)).max(0)as usize;
    if b.top.iter().take(left).any(|c|useful(c,b.max_energy)){return 0.}
    left=left.saturating_sub(b.top.len());
    let n=b.bag.iter().map(|x|x.1).sum::<usize>();
    let good=b.bag.iter().filter(|(c,_)|useful(c,b.max_energy)).map(|x|x.1).sum::<usize>();
    let mut p=1.;
    for i in 0..left.min(n){p*=(n-good).saturating_sub(i)as f64/(n-i)as f64}
    if left>n{
        // Unknown cards beyond the next shuffle give an opportunity, not a promised escape.
        if b.bottom.iter().take(left-n).any(|c|useful(c,b.max_energy)){return 0.}
        if left>n+b.bottom.len(){p*=0.5}
    }
    p
}
pub fn risk(b:&Board,value:f64)->f64{
    let k=left(b);
    if k==0{return value}
    let dmg=(18.+2.0*power(&b.powers,"Strength")as f64).clamp(9.,48.);
    let slack=hp(b)as f64-dmg*k as f64;
    let exposed=1./(1.+(-slack/14.).clamp(-12.,12.).exp());
    let hazard=(miss(b,k)+0.06).min(1.)*exposed;
    let dead=b.hp as f64+155.;
    value+hazard*(dead-value).max(0.)
}
