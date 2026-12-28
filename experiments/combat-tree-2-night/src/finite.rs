// The existing model has no meaningful enemy/phase encoding in these rooms.
// Explicit public surrogate for a finite encounter. No net call, no pruning.
fn physical(g: &Game, s: &State) -> bool {
    s.x[121] != 0 || matches!(g.enemy,120..=123|127|128|201..=206)
}
fn public_leaf(g: &Game, f: Front) -> i64 {
    let m=f.m;
    let s=&m.state;
    if s.won(){return 0}
    let x=&s.x;
    let (attack,guard)=telegraph(g,s);
    let n=HP.iter().filter(|&&i|x[i]!=0).count() as i64;
    let mut hp=i64::from(living(s));
    if g.enemy==128 && x[12]<2{hp+=45}
    let burn=(attack.saturating_sub(guard) as i64).saturating_sub(x[168] as i64).max(0);
    let avail=(x[18] as i64).min(6);
    let cards=(s.h.to_le_bytes().iter().map(|&k|k as i64).sum::<i64>()+i64::from(m.draw)).min(10);
    let boost=(i64::from(x[17])+2*i64::from(x[145])).min(12);
    let mut setup=0;
    for j in 0..5 {
        if x[HP[j]]>0 {
            setup+=i64::from(x[VUL[j]].min(2))*1440+i64::from(x[WEAK[j]].min(2))*1800;
        }
    }
    let rate=if g.enemy==122{540}else if g.enemy>=201{415}else{385};
    let future=hp*rate*6/(6+boost)+(n-1).max(0)*3100-setup;
    let delta=if m.turn {
        (burn-7).max(0)*285-(avail-3)*2040-(cards-5)*580
    }else{
        burn*875-avail.min(cards)*2790-(cards-avail).clamp(0,4)*260
    };
    (future+delta-i64::from(items(s))*1600).max(0)
}
