// Starting at the next revealed hand, choose after seeing the hand. The
// returned plan is an estimate, not a legal endpoint witness or paid HP.
pub(crate) fn next_offer(v:View,book:&Prices,series:Option<&Series>,fixed:bool)->Option<(f64,usize,[i32;6])>{
    let b=v.combat?;
    if b.choice.is_some(){return None}
    let lag=b.turn.checked_sub(book.start)? as usize;
    let hp=b.enemies.iter().map(|e|e.hp.max(0)).sum::<i32>();
    if hp<=0{return None}
    if let Some(s)=series {
        if roster(b)==s.id && lag<s.tables[0].surfaces.len(){
            if let Some(p)=forecast(v){
                let mut pile=0.;
                let mut count=0;
                let mut rec=[0;6];
                let due=p.due.iter().sum::<i32>();
                for (i,e)in b.enemies.iter().enumerate(){
                    if e.hp<=0{continue}
                    let mut q=f64::INFINITY;
                    let mut picked=[0;6];
                    for &(x,y,d)in &p.options[i]{
                        let h1=(e.hp-x).max(0);let h2=(hp-e.hp-y).max(0);
                        let hit=(if h1>0 {p.due[i]}else{0})+(if h2>0{due-p.due[i]}else{0});
                        let paid=(hit-d).max(0);
                        let Some(later)=s.tables[i].price(lag,h1,h2)else{continue};
                        let estimate=paid as f64+later as f64/12.;
                        if estimate<q{
                            q=estimate;
                            picked=[i as i32,x,y,d,paid,later]
                        }
                    }
                    if q.is_finite(){
                        if count==0{rec=picked}
                        pile+=q;count+=1;
                    }
                }
                if count>0{return Some((pile/count as f64,count,rec))}
            }
        }
    }
    let estimate=supply(v)?;
    let mut best=f64::INFINITY;
    let mut rec=[0;6];
    for &(x,d) in &estimate.front{
        let rem=(hp-x).max(0);
        let paid=if rem==0{0}else{(estimate.attack-d).max(0)};
        let later=if fixed {6*rem}else{*book.curves.get(lag)?.get(rem as usize)?};
        let val=paid as f64+later as f64/12.;
        if val<best{
            best=val;
            rec=[-1,x,0,d,paid,later]
        }
    }
    best.is_finite().then_some((best,0,rec))
}
