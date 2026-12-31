    use crate::window::{Pool,Quote,answer,settle};
    if !revealed{for u in &live{ledger.count(u)}}
    let price=|c:&CardFact|ledger.price(c,origin,false);
    let mut pool=Pool{top:origin.top.iter().map(price).collect(),unknown:Vec::new(),
        bottom:origin.bottom.iter().map(price).collect(),discard:origin.discard.iter().chain(&origin.play).map(price).collect()};
    for (c,n) in &origin.bag{pool.unknown.extend(std::iter::repeat_n(price(c),*n))}
    let fixed=pool.discard.len();
    let detonation=b.enemies.iter().filter(|e|e.hp>0).map(|e|power(&e.powers,"SteamEruption")).sum::<i32>();
    let debt=(detonation-7).max(0) as f64+
        if later>0{let mut born=vec![(19,5.25);later as usize];remaining(&mut born,strength)}else{0.};
    let mut result=Forecast{value:f64::INFINITY,front:menu.len(),..Default::default()};
    let mut state=Vec::with_capacity(targets.len());let mut post=Vec::with_capacity(targets.len());
    let mut threat=Vec::with_capacity(targets.len());
    let mut law=Vec::new();let mut samples=Vec::new();
    let mut previous=None;
    let (mut values,mut prices,mut column,mut service)=(vec![],vec![],vec![],vec![]);
    let delta=i32::from(!revealed);
    let energy=if revealed{b.energy.max(0)}else{b.max_energy.max(1)};
    for w in &menu{
        let next=if cfg.erase{power(&anchor.powers,"Strength")}else{strength+w.power};
        // All current payments which leave the same pool and conversion share
        // the conditional frontiers. Different power or exhaust schedules do not.
        if previous!=Some((w.out,next)){
            previous=Some((w.out,next));
            law.clear();samples.clear();
            pool.discard.truncate(fixed);
            for (j,c)in origin.hand.iter().enumerate(){
                if c.kind!="AscendersBane" && w.out&(1<<j)==0{pool.discard.push(price(c))}
            }
            for k in 0..cfg.cols{
                let mut pending=pool.clone();
                let h=pending.deal(5,cfg.salt^k as u64);
                for u in &h{ledger.count(u)}
                if cfg.report{samples.push([h.iter().map(|x|x.hit).sum(),h.iter().map(|x|x.guard).sum(),h.iter().map(|x|x.fee).sum()])}
                let choices=bundles(&h,energy,next,dex,power(p,"Weak")>delta,power(p,"Frail")>delta);
                let mut cache=vec![];let mut offers=vec![];
                for m in choices{
                    let key=(m.out,m.power);
                    let pointer=cache.iter().position(|(stamp,_)|*stamp==key).unwrap_or_else(||{
                        let mut base=pending.clone();base.retire(&h,m.out);
                        let mut following=vec![];
                        for l in 0..cfg.far{
                            let mut local=base.clone();
                            let third=local.deal(5,mix(cfg.salt^0xbaa5^((k as u64)<<32)^l as u64));
                            for u in &third{ledger.count(u)}
                            ledger.third.set(ledger.third.get()+1);
                            let options=bundles(&third,b.max_energy.max(1),next+m.power,dex,
                                power(p,"Weak")>delta+1,power(p,"Frail")>delta+1);
                            following.push(options);
                        }
                        cache.push((key,following));cache.len()-1
                    });
                    offers.push((m,pointer,h.len().saturating_sub(m.out.count_ones() as usize)));
                }
                law.push((offers,cache))
            }
        }
        for i in 0..targets.len(){
            if i>0&&w.single+w.vuln==0{break}
            state.clear();values.clear();prices.clear();column.clear();service.clear();
            let mut incoming=0;
            for (j,e) in targets.iter().enumerate(){
                let mut u=if revealed{*e}else{after(*e,*w,i==j)};
                if cfg.erase{u.vuln=(anchor.enemies.get(j).map_or(0,|v|power(&v.powers,"Vulnerable"))-1).max(0)}
                if u.hp>0{state.push(u);if !revealed{incoming+=e.due}}
            }
            let cost=(incoming-b.block-w.guard).max(0);
            let now=cost as f64+if cost>=b.hp{1500.}else{0.};
            for (offers,cache)in &law{
                let mut chosen=[0.;4];let mut winning=f64::INFINITY;
                let (slot,bid)=answer(offers,|(m,id,left)|{
                    let mut best=Quote{loss:f64::INFINITY,..Default::default()};
                    for focus in 0..state.len().max(1){
                        if focus>0&&m.single+m.vuln==0{break}
                        let mut due=0;post.clear();
                        for (j,&e)in state.iter().enumerate(){
                            let mut t=after(e,*m,focus==j);
                            let(hit,setup)=if focus==j{(m.all+m.single,if cfg.fade{0}else{m.vuln})}else{(m.all,0)};
                            (t.hp,t.vuln)=settle(e.hp,e.block,e.vuln,hit,setup);
                            if t.hp>0{due+=e.due;post.push(t)}
                        }
                        let fee=(due-m.guard-if revealed{b.block}else{0}).max(0);
                        let mut offer=Quote::default();
                        let following=&cache[*id].1;
                        let risk=if cost+fee>=b.hp{6.}else{0.};
                        if post.is_empty()||following.is_empty(){
                            threat.clear();threat.extend(post.iter().map(|t|(t.hp,t.pressure)));
                            let tail=remaining(&mut threat,next+m.power);
                            offer.sample(1.,fee as f64+risk+tail,fee as f64,fee==0,*left);
                        }else{
                            for responses in following{
                                let(mut mark,mut paid)=(f64::INFINITY,0);
                                for n in responses{
                                    for q in 0..post.len(){
                                        if q>0 && n.single==0{break}
                                        let mut bill=0;threat.clear();
                                        for (j,e)in post.iter().enumerate(){
                                            let (hp,_)=settle(e.hp,e.block,e.vuln,n.all+if q==j{n.single}else{0},0);
                                            if hp>0{bill+=e.due;threat.push((hp,e.pressure))}
                                        }
                                        let damage=(bill-n.guard).max(0);
                                        let tail=remaining(&mut threat,next+m.power+n.power);
                                        let total=damage as f64+tail+if cost+fee+damage>=b.hp && risk==0.{6.}else{0.};
                                        if total<mark{mark=total;paid=damage}
                                    }
                                }
                                offer.sample(1./following.len()as f64,fee as f64+risk+mark,(paid+fee)as f64,fee+paid==0,*left);
                            }
                        }
                        if offer.loss<best.loss-1e-10{best=offer}
                        if offer.loss<winning-1e-10{winning=offer.loss;chosen=[due as f64,fee as f64,offer.loss-fee as f64-risk+debt,risk]}
                    }
                    best
                });
                values.push(bid.loss+debt);
                if cfg.report{
                    prices.push(chosen);column.push(word(offers[slot].0));
                    service.push([1.-bid.fail,bid.payment,bid.stock,bid.uncovered]);
                }
            }
            let v=now+values.iter().sum::<f64>()/law.len()as f64;
            if v<result.value{result.value=v;result.now=now;result.focuses=i;result.later.clone_from(&values);
                result.finish=word(*w);result.prices.clone_from(&prices);result.column.clone_from(&column);
                result.samples.clone_from(&samples);result.service.clone_from(&service)}
        }
    }
    result
}
