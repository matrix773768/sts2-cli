// Optional extra verification. The first comparison has the exact b7 interface.
// Shared information proposes one alternative. Only new columns may adopt it.
impl Search2<'_>{
 fn challenge_ss(&mut self,index:u64,style:u64){
    use serde_json::json;
    let mode=opt_d("SS1_MODE",2);
    let tau=opt_d("SS1_TAU",15)as f64*0.01;
    let n=opt_d("SS1_N",48).clamp(2,96)as usize;
    let root=&self.nodes[0];
    let start=root.win;
    if root.acts.len()<2||root.acts[start].f.m.state.won()&&!loss(&root.acts[start].f.m.state){return}
    let base=root.acts.iter().map(|a|scaled_t(a.v) as f64*1e-9).collect::<Vec<_>>();
    let (other,alt)=if mode==2{(start,base.clone())}else{
        let v=self.reverse_ss(mode);
        (v.best[0],v.root.iter().map(|&x|scaled_t(x) as f64*1e-9).collect())
    };
    let pool=self.pool12.as_mut().unwrap();
    let mut cache=std::collections::HashMap::new();
    let mut end=|i:usize,salt:u64|*cache.entry((i,salt)).or_insert_with(||
        pool.sample(root.acts[i].f.path as usize,salt));
    let b=correction12(&mut self.grid12,start,&base,index,&mut end);
    let mut shortlist=vec![];
    let mut best=b;
    let u=|x:i64| if x>0{x as f64+48.}else{0.};
    if style==1{
        best=if root.acts[other].f.m.state.won()&&!loss(&root.acts[other].f.m.state){other}
            else{correction12(&mut shortlist,other,&alt,index,&mut end)};
    }else if self.grid12.len()>=24{
        let mut sum=vec![0.;base.len()];let mut sq=sum.clone();
        for row in self.grid12.iter().take(24){
            let mut util=vec![0.;base.len()];
            for a in row[2..].chunks_exact(2){util[a[0]as usize]=u(a[1])}
            for j in 0..base.len(){
                let diff=util[j]-util[b];
                sum[j]+=diff;sq[j]+=diff*diff
            }
        }
        let mut high=-1e50;
        for i in 0..base.len(){
            if i==b||sq[i]==0.{continue}
            let d=sum[i]/24.;
            let se=((sq[i]/24.-d*d).max(0.)/23.).sqrt();
            let evidence=(base[i]-alt[i]-base[b]+alt[b]).clamp(-9.,9.);
            let p=(base[b]-base[i]).clamp(-9.,9.);
            let mut z=match style{
                2=>d,3=>d-0.18*se,4=>d+0.35*se,
                5=>d-0.18*se+0.13*p,6=>d+0.35*se+0.13*p,
                7=>d+0.75*se,8=>d+0.1*se,_=>panic!("strategy")
            };
            z+=tau*evidence;
            if z>high+1e-10{best=i;high=z}
        }
    }
    drop(end);
    let paid=pool.steps;
    pool.risk.push(vec![start as i64,b as i64,paid as i64]);
    let mut chosen=b;
    let mut trial=vec![];
    if best!=b{
        let mut tot=0.;let mut sq=0.;
        for k in 0..n{
            let key=0xa748347532000000^(index<<18)^((k as u64)<<10);
            let Some(old)=pool.sample(root.acts[b].f.path as usize,key)else{break};
            let Some(new)=pool.sample(root.acts[best].f.path as usize,key)else{break};
            trial.push([old,new]);let d=u(new as i64)-u(old as i64);
            tot+=d;sq+=d*d;
        }
        let mean=tot/n as f64;
        let se=((sq/n as f64-mean*mean).max(0.)/(n-1)as f64).sqrt();
        if trial.len()==n&&mean>0.18*se+0.28{chosen=best}
    }
    self.note_ss=json!({"method":style,"mode":mode,"weight":tau,"n":n,
             "before":start,"anchor":b,"other":other,"alternate":alt,"rival":best,
             "more":shortlist,"extra":trial,"cached":cache.len(),"adopt":chosen,
             "added":pool.steps-paid});
    self.nodes[0].win=chosen;
 }
}
