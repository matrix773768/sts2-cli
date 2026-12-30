// Search priority is a heuristic. It is never read as reach probability.
impl Search2<'_>{
 fn post_ss(&mut self,i:usize,batch:&[Credit]){
    if batch.len()<2||self.nodes[i].p<1.-1e-10{return}
    let Some(pool)=self.pool12.as_ref()else{return};
    let choice=pool.pick_ss;
    if choice==0{return}
    let mut order=Vec::new();
    for c in batch{
        if c.link==NIL||!self.nodes[c.link].acts.iter().any(Move2::need){continue}
        let s=&self.states[c.law.id].s;
        let index=u64::from_le_bytes(s.x[152..160].try_into().unwrap())as usize;
        let x=*pool.mid_ss.get(&index).unwrap();
        let b=c.init*0.001;
        let cost=c.law.t.via*0.001+b;
        order.push((c.link,x,c.law.p,b,cost,s.x[32]as f64,s.x[120]as f64));
    }
    let n=order.len();
    if n==0{return}
    let k=pool.batch_ss.min(n);
    let total=order.iter().map(|s|s.2).sum::<f64>();
    if total<1e-11{return}
    if choice==2{order.sort_by(|a,b|a.3.total_cmp(&b.3))}
    else{order.sort_by(|a,b|a.1.total_cmp(&b.1))}
    let mut used=vec![false;n];
    let mut center=0.;
    let ranks=order.iter().map(|a|{
        center+=a.2;
        (center-0.5*a.2)/total
    }).collect::<Vec<_>>();
    let mean=order.iter().map(|s|s.2*s.4).sum::<f64>()/total;
    for t in 0..k{
        let u=(t as f64+0.5)/(k as f64);
        let score=|j:usize|{
            let s=order[j];
            if choice==3{
                let mut distance=if t==0{1.0}else{4.};
                if t>0{
                    for (h,b)in used.iter().enumerate(){
                        if *b{
                            let v=order[h];
                            let d=0.1+(s.1-v.1).abs()+0.06*(s.3-v.3).abs()+0.07*(s.5-v.5).abs();
                            distance=f64::min(d,distance);
                        }
                    }
                }
                let risk=if s.5>=s.6{1.75}else{1.};
                let bias=if t==0{1./(1.+0.1*(s.4-mean).abs())}else{1.};
                s.2*risk*distance*bias
            }else if choice==4{s.2/(1.+s.3*0.01)}
            else{-(ranks[j]-u).abs()}
        };
        let j=(0..n).filter(|&j|!used[j]).max_by(|&a,&b|score(a).total_cmp(&score(b))).unwrap();
        used[j]=true;
        let node=&mut self.nodes[order[j].0];
        node.plan_ss=total/(k as f64)*(1.-0.03*(t.min(15)as f64));
    }
    self.z.fuel+=200+n as u64*(80+20*k as u64);
 }
}
