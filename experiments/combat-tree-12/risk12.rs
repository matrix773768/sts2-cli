// A paired estimate of the finite-horizon correction, inside the root.
// Each column uses fresh tickets. No candidate sees a future outcome in
// choosing its next action. Raw tree quotes and all terminal pairs are kept.
fn correction12(initial:usize, costs:&[f64], seed:u64, mut end:impl FnMut(usize,u64)->Option<u8>)->usize {
    let mut run=|stage:usize,ids:&[usize],n:usize|->Option<Vec<f64>>{
        let mut dif=vec![0.;ids.len()]; let mut sq=dif.clone();
        for k in 0..n {
            let ticket=(seed^(stage as u64*4451)^(k as u64*9973))^0xb185ef235b0479ab;
            let mut hp=Vec::new();
            for &i in ids {hp.push(end(i,ticket)?);}
            let u=|h:u8|if h==0{0.0}else{h as f64+48.0};
            print!("R12 {stage} {k}");
            for (j,&h) in hp.iter().enumerate(){
                let d=u(h)-u(hp[0]);
                dif[j]+=d;sq[j]+=d*d;
                print!(" {} {h}",ids[j]);
            }
            println!();
        }
        let mut score=vec![];
        for (j,&i) in ids.iter().enumerate(){
            let d=dif[j]/n as f64;
            let se=((sq[j]/n as f64-d*d).max(0.)/(n-1) as f64).sqrt();
            let prior=(costs[i]-costs[initial]).clamp(0.,12.);
            score.push(d-0.13*prior-0.18*se-0.28);
        }
        Some(score)
    };
    let mut order:Vec<_>=(0..costs.len()).collect();
    order.swap(0,initial);
    let Some(d)=run(0,&order,24)else{return initial};
    let mut top=(1..order.len()).filter(|&i|d[i]>0.).collect::<Vec<_>>();
    if top.is_empty(){return initial}
    top.sort_by(|&i,&j|d[j].total_cmp(&d[i]));
    let ids=std::iter::once(initial).chain(top.iter().take(3).map(|&i|order[i])).collect::<Vec<_>>();
    let Some(b)=run(1,&ids,48)else{return initial};
    let j=(1..ids.len()).max_by(|&i,&j|b[i].total_cmp(&b[j])).unwrap();
    if b[j]<=0.{return initial}
    let Some(f)=run(2,&[initial,ids[j]],64)else{return initial};
    if f[1]>0.{ids[j]}else{initial}
}
impl Search2<'_>{
 fn survival12(&mut self,index:u64){
    let s=self.states[0].s;
    let r=&self.nodes[0];
    if s.x[121]==0||r.acts.len()<2||r.acts[r.win].f.m.state.won()&&!loss(&r.acts[r.win].f.m.state){return}
    let fronts:Vec<_>=r.acts.iter().map(|a|a.f).collect();
    let costs:Vec<_>=r.acts.iter().map(|a|scaled_t(a.v)as f64*1e-9).collect();
    let g=self.data.p.game;
    let mut w=Work::default();let mut stats=PorStats::default();
    let mut memo=HashMap::<State,Front>::default();
    let mut steps=0;
    let best=correction12(r.win,&costs,index,|i,salt|{
        let mut rs=stream(0,salt,0);
        let mut f=fronts[i];
        for _ in 0..96{
            steps+=1;
            let y=draw(g,f.m,&mut w,&mut rs);
            if y.won(){return Some(y.x[120])}
            if let Some(&q)=memo.get(&y){f=q;continue}
            if telegraph(g,&y).0>170{return None}
            let m=por_plan(&mut self.data.p,y,3,&mut stats)?;
            let mut low=i64::MAX;
            for u in m {
                let grade=if u.m.state.won(){0}else{self.data.net.bill(g,u)};
                let b=grade+u.spent as i64*1000;
                if b<low{low=b;f=u}
            }
            if low==i64::MAX{return None}
            memo.insert(y,f);
        }
        None
    });
    println!("U12 {} {best} {steps} {} {}",r.win,memo.len(),stats.edges);
    self.nodes[0].win=best;
 }
}
