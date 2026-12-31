// In a public death-interrupt phase the task changes from reducing enemy HP to
// surviving the outstanding bill. Never assign output demand to a sentinel.
fn countdown(b:&Board,cfg:&Config,prior:Option<&Board>)->Option<Forecast>{
    let mut emergency=false;let mut trigger=0;let mut attack=0;let mut others=0;
    for e in b.enemies.iter().filter(|e|e.hp>0){
        let(a,n)=e.attack.unwrap_or_default();
        attack+=a.max(0)*n as i32;
        if e.max_hp>=100_000_000{
            emergency=true;
            if a==0 {trigger+=power(&e.powers,"SteamEruption").max(0);}
        }else{others+=e.hp}
    }
    if !emergency{return None}
    let dex=power(&b.powers,"Dexterity");
    let ready=b.hand.iter().map(|c|unit(c,true)).collect::<Vec<_>>();
    let best=|h:&[Unit],e:i32,f:bool|bundles(h,e,0,dex,false,f).iter().map(|w|w.guard).max().unwrap_or(0);
    let now=(attack-b.block-best(&ready,b.energy,power(&b.powers,"Frail")>0)).max(0);
    let mut risk=vec![];
    if trigger>0{
        let stock=Stock::new(b);
        for j in 0..cfg.cols{
            let next=stock.hand(cfg.salt^j as u64);
            let loss=(trigger-best(&next,b.max_energy,power(&b.powers,"Frail")>1)).max(0);
            risk.push(loss as f64+if loss+now>=b.hp{300.}else{0.});
        }
    }
    let due=now as f64+if now>=b.hp{1500.}else{0.};
    let total=due+risk.iter().sum::<f64>()/risk.len().max(1)as f64+others as f64*0.3;
    let _=prior;
    Some(Forecast{value:total,now:due,later:risk,..Default::default()})
}
