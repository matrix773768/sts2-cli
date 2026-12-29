//! Risk of a future unresolved attack. Heuristic only; no paid receipt enters this estimate.
use super::*;
use tactics8::*;
// Zero means that there is no observed, active liability. Once a creature
// is at the sentinel its resolution is handled by the simulation itself.
pub fn live(b:&Board)->i32{
    b.enemies.iter().filter(|e|e.hp>0&&!beaten(e)).map(|e|power(&e.powers,"SteamEruption")).max().unwrap_or(0)
}
pub fn near(b:&Board)->bool{
    let amount=live(b);
    amount!=0&&hp(b)<=84
}
pub fn unresolved(b:&Board,rule:usize,rough:f64,healing:f64)->f64{
    let steam=live(b);
    if rule==0||rule==1&&steam==0||pending(b){return rough-healing}
    let pressure=hp(b)as f64;
    let block=(9.+1.3*power(&b.powers,"Dexterity")as f64).clamp(4.,22.);
    let strength=power(&b.powers,"Strength")as f64;
    let turns=pressure/(18.+2.3*strength).clamp(9.,55.);
    let stacks=if steam>0{(steam as f64+3.0*(turns-1.).max(0.)-block).max(0.)}else{0.};
    let loss=(rough+stacks).max(0.);
    let pool=b.hp as f64;
    // Converge to the same finite payoff used at native deaths. Do not assign another
    // explosion cost at an already resolved terminal, or a second heal on death.
    let width=(5.5+turns*1.25).min(22.);
    let risk=1./(1.+((pool-loss)/width).clamp(-14.,14.).exp());
    let recover=if relic(b,"BurningBlood"){6.0_f64.min((b.max_hp-b.hp)as f64+loss)}else{0.};
    (1.-risk)*(loss.min(pool)-recover)+risk*(pool+155.)
}
