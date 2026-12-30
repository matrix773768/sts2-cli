// A common grid in public probability coordinates. Matching coordinates do
// not imply identical outcomes. No joint probability replaces either marginal.
impl Store{
 pub fn regular_ss(&mut self,idx:usize,n:usize)->Res<Vec<Row>>{
    assert!(n>=1&&n<=48);
    let mut holes=vec![(0.,1.)];let mut out=vec![];
    let mut trace=vec![];let mut hits=vec![];
    for k in 0..n{
        if holes.is_empty(){break}
        let jitter=match self.layout_ss{
            2=>0.07+0.86*rank(0x5a6744f3^k as u64),
            3=>0.07+0.86*rank(0x42647714^k as u64),
            _=>0.5
        };
        let mut r=(k as f64+jitter)/n as f64;
        // Defer collisions until all original strata have had a turn.
        let Some(m)=holes.iter().position(|&(l,h)|l<r&&r<h)else{continue};
        let (a,b)=holes.swap_remove(m);
        r=r.clamp(a,b);
        self.step_ss(idx,r,a,b,&mut holes,&mut out,&mut hits,&mut trace)?;
    }
    while !holes.is_empty()&&out.len()<n{
        let i=(0..holes.len()).max_by(|&j,&k|(holes[j].1-holes[j].0).total_cmp(&(holes[k].1-holes[k].0))).unwrap();
        let (a,b)=holes.swap_remove(i);
        let r=a+(b-a)*0.50287;
        self.step_ss(idx,r,a,b,&mut holes,&mut out,&mut hits,&mut trace)?;
    }
    let mut ranks:Vec<_>=(0..out.len()).collect();
    ranks.sort_by(|&i,&j|hits[i].0.total_cmp(&hits[j].0));
    let mut last=0.;let mut residual=0.;
    for (t,&i)in ranks.iter().enumerate(){
        let next=if t+1==ranks.len(){1.}else{0.5*(hits[i].1+hits[ranks[t+1]].0)};
        let row=&mut out[i];
        row.p=(next-last).max(row.real);
        self.mid_ss.insert(row.id,0.5*(last+next));
        assert!(row.real>=0.&&next-last+1e-11>=row.real);
        residual+=row.p-row.real;last=next;
    }
    if self.trace{self.laws.push(json!([idx,trace,residual,out.iter().map(|r|r.p).collect::<Vec<_>>(),hits]))}
    out.retain(|q|q.p>0.);
    self.atoms+=out.len();self.residual+=residual;
    if residual<=1e-12{self.exact+=1}else{self.approx+=1}
    assert!((out.iter().map(|q|q.p).sum::<f64>()-1.).abs()<1e-9);
    Ok(out)
 }
 fn step_ss(&mut self,j:usize,r:f64,a:f64,b:f64,gaps:&mut Vec<(f64,f64)>,
        out:&mut Vec<Row>,hits:&mut Vec<(f64,f64)>,trace:&mut Vec<V>)->Res<()>{
    let f=&self.fronts[j];let mut e=edge(&mut self.w,&f.before,&f.op,Some(r),0.)?;
    let z=&e.law;
    assert!(z.p>0. && z.lo<=r+1e-10 && z.lo+z.p>=r-1e-10);
    let l=z.lo.clamp(a,b);let h=(z.lo+z.p).clamp(l,b);
    if l>a+1e-13{gaps.push((a,l))}
    if b>h+1e-13{gaps.push((h,b))}
    let via=e.pos.spent-f.before.spent+if e.pos.s.is_over&&!e.pos.s.player_won{DEATH}else{0.};
    e.pos.spent=0.;
    if self.trace{trace.push(json!([a,b,r,z.lo,z.p,&z.way]))}
    hits.push((l,h));
    out.push(Row{real:h-l,id:self.states.len(),p:h-l,via,turn:matches!(f.op.run,Action::EndTurn)});
    self.states.push(e.pos);Ok(())
 }
}
