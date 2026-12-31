// Relative to the public decision, finish this hand -> plan the next
// pressure window -> charge a fluid tail. Ending early buys no extra window.
fn remaining(threat:&mut Vec<(i32,f64)>,str_:i32)->f64{
    if threat.is_empty(){return 0.}
    threat.sort_by(|a,b|(a.0 as f64*b.1).total_cmp(&(b.0 as f64*a.1)));
    let mut elapsed=0.;let mut result=0.;
    let pace=(20.+1.9*str_ as f64).max(8.);
    for &(hp,pr) in threat.iter(){
        elapsed+=hp as f64/pace;
        result+=pr*(elapsed-0.36).max(0.)+hp.min(12)as f64*0.09;
    }
    (result-4.9*(elapsed-0.36).max(0.)).max(0.)
}
#[derive(Clone,Debug,Default)]
pub struct Forecast{pub value:f64,pub now:f64,pub later:Vec<f64>,pub samples:Vec<[i32;3]>,pub focuses:usize,pub front:usize,
 pub finish:[i32;5],pub prices:Vec<[f64;4]>,pub column:Vec<[i32;5]>}
fn word(w:Mix)->[i32;5]{[w.single,w.all,w.guard,w.power,w.vuln]}
pub fn forecast(b:&Board,anchor:&Board,cfg:&Config,prior:Option<&Board>)->Forecast{
    let targets=tasks(b);let p=&b.powers;
    if targets.is_empty(){return Forecast{value:3.,..Default::default()}}
    let strength=power(p,"Strength");let dex=power(p,"Dexterity");
    let revealed=prior.is_some();
    let live=b.hand.iter().map(|c|unit(c,true)).collect::<Vec<_>>();
    let menu=if revealed{vec![Mix::default()]}else{bundles(&live,b.energy,strength,dex,power(p,"Weak")>0,power(p,"Frail")>0)};
    let origin=if cfg.common{anchor}else{prior.unwrap_or(b)};
    let stock=Stock::new(origin);
    let next=if cfg.erase{power(&anchor.powers,"Strength")}else{strength};
    let mut law=Vec::new();let mut samples=Vec::new();
    for k in 0..cfg.cols{
        let h=stock.hand(cfg.salt^k as u64);
        samples.push([h.iter().map(|x|x.hit).sum(),h.iter().map(|x|x.guard).sum(),h.iter().map(|x|x.fee).sum()]);
        let energy=if revealed{b.energy.max(0)}else{b.max_energy.max(1)};
        let delta=i32::from(!revealed);
        law.push(bundles(&h,energy,next,dex,power(p,"Weak")>delta,power(p,"Frail")>delta))
    }
    let mut result=Forecast{value:f64::INFINITY,samples,front:menu.len(),..Default::default()};
    let mut state=Vec::with_capacity(targets.len());let mut values=Vec::with_capacity(law.len());
    let mut threat=Vec::with_capacity(targets.len());
    let mut prices=vec![];let mut column=vec![];
    for w in &menu{
        for i in 0..targets.len(){
            if i>0&&w.single+w.vuln==0{break}
            state.clear();values.clear();prices.clear();column.clear();
            let mut incoming=0;
            for (j,e) in targets.iter().enumerate(){
                let mut u=if revealed{*e}else{after(*e,*w,i==j)};
                if cfg.erase{
                    u.vuln=(anchor.enemies.get(j).map_or(0,|v|power(&v.powers,"Vulnerable"))-1).max(0);
                }
                if u.hp>0{state.push(u);if !revealed{incoming+=e.due}}
            }
            let cost=(incoming-b.block-w.guard).max(0);
            let now=cost as f64+if cost>=b.hp{1500.}else{0.};
            for future in &law{
                let mut best=if state.is_empty(){0.}else{1e8};
                let mut payment=[0.;4];let mut bundle=Mix::default();
                for m in future{
                    for focus in 0..state.len(){
                        if focus>0&&m.single==0{break}
                        let mut due=0;threat.clear();
                        for (j,e)in state.iter().enumerate(){
                            let t=after(*e,*m,focus==j);
                            if t.hp>0{due+=e.due;threat.push((t.hp,e.pressure));}
                        }
                        let fee=(due-m.guard-if revealed{b.block}else{0}).max(0);
                        let tail=remaining(&mut threat,next+if cfg.erase{0}else{w.power}+m.power);
                        let risk=if cost+fee>=b.hp{6.}else{0.};
                        let est=fee as f64+tail+risk;
                        if est<best{best=est;payment=[due as f64,fee as f64,tail,risk];bundle=*m}
                    }
                }
                values.push(best);
                if cfg.report{prices.push(payment);column.push(word(bundle))}
            }
            let v=now+values.iter().sum::<f64>()/law.len()as f64;
            if v<result.value{result.value=v;result.now=now;result.focuses=i;result.later.clone_from(&values);
                result.finish=word(*w);result.prices.clone_from(&prices);result.column.clone_from(&column)}
        }
    }
    result
}
