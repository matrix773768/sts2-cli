// Offline laboratory. No results from this code are fed back into online play.
impl Search2<'_>{
 fn cell_ss(&self,mut pos:crate::kernel9::Position,inspect:bool,fuel:u64)->serde_json::Value{
    use serde_json::json;
    let via=pos.spent+if pos.s.is_over&&!pos.s.player_won{128.}else{0.};
    pos.spent=0.;
    if pos.s.is_over{return json!({"via":via,"base":0.,"end":true,"win":pos.s.player_won,"deep":0.,"one":0.})}
    let t=Instant::now();
    let public=crate::wide12::pub_ss(&pos);
    let pool=Store::new(pos,inspect,false,false);
    let s=handle12(&pool,0);
    let mut cfg=self.cfg;
    cfg.depth=4;cfg.fuel=0;
    let mut child=Search2::blank(self.data.p.game,s,self.data.net,cfg);
    child.pool12=Some(pool);
    let i=child.intern(s);
    let k=child.price_list(i,false).unwrap();
    child.push(i,k,0,1.,(NIL,0),0);
    let r=&child.nodes[0];let base=r.price()/1000.;let first=r.win;
    let pool=child.pool12.as_ref().unwrap();
    let menu=r.acts.iter().map(|a|{
        let f=&pool.fronts[a.f.path as usize];
        json!([&f.seq,crate::wide12::label_ss(&pool.states[0],&f.seq),a.b/1000.,f.terminal,f.random,
               matches!(f.op.run,crate::Action::EndTurn),f.before.spent])
    }).collect::<Vec<_>>();
    let shallow=t.elapsed().as_nanos();
    for j in 0..child.nodes[0].acts.len(){
        if child.nodes[0].acts[j].need(){child.expand(0,j).unwrap();}
    }
    let r=&child.nodes[0];let one=r.price()/1000.;
    let cost=child.z.fuel;
    let fixed=r.acts[first].v/1000.;
    let at=t.elapsed().as_nanos();
    if fuel>0&&child.z.fuel<fuel{
        child.stop=fuel;
        child.allocate();
    }
    let r=&child.nodes[0];let pool=child.pool12.as_ref().unwrap();
    let bills=r.acts.iter().map(|a|a.v/1000.).collect::<Vec<_>>();
    let checks=pool.w.checks;
    let mut stop=[0.;12];child.coverage_d(0,r.win,1.,0,false,false,&mut stop);
    assert!((stop[4..8].iter().sum::<f64>()-1.).abs()<1e-7);
    json!({"via":via,"end":false,"pub":public,"menu":menu,"base":base,"one":one,"deep":r.price()/1000.,
          "fixed1":fixed,"first":first,"chosen":r.win,"bills":bills,"term":stop[4],"coverage":stop,
          "work":[cost,child.z.fuel,child.z.commits,child.nodes.len(),checks],
          "times":[shallow,at-shallow,t.elapsed().as_nanos()-at]})
 }
 fn grid_ss(&self)->serde_json::Value{
    use serde_json::json;
    let pool=self.pool12.as_ref().unwrap();
    let fuel=opt_d("SS1_REF",0)*1000;
    let n=opt_d("SS1_GRID",0)as usize;
    let small=opt_d("SS1_SMALL",0);
    let mut order=(0..pool.fronts.len()).filter(|&j|!pool.fronts[j].terminal).collect::<Vec<_>>();
    order.sort_by(|&i,&j|pool.fronts[i].base.total_cmp(&pool.fronts[j].base));
    let mut w=crate::kernel9::Work::default();w.inspect=pool.w.inspect;
    let mut arms=vec![];let mut support=vec![];
    for &i in &order{
        let f=&pool.fronts[i];
        let y=crate::kernel9::edge(&mut w,&f.before,&f.op,Some(0.4631),0.).unwrap();
        if y.law.p<1.-1e-10{
            if small==0||crate::wide12::cells_ss(f,n,&mut w).0{support.push(i)}
        }
        if support.len()==2{break}
    }
    let mut both=support.clone();
    if both.len()==1{
        if let Some(&i)=order.iter().find(|&&i|i!=both[0]&&
           (small==0||crate::wide12::cells_ss(&pool.fronts[i],n,&mut w).0)){both.push(i)}
    }
    for i in both{
        let f=&pool.fronts[i];
        let (full,group)=crate::wide12::cells_ss(f,n,&mut w);
        let rows=group.into_iter().map(|(l,h,p,r,y)|{
            let mut ans=self.cell_ss(y.clone(),w.inspect,fuel);
            if small>0 && !y.s.is_over{
                ans["proof"]=crate::wide12::cert_ss(y,w.inspect,small as usize);
            }
            json!([l,h,p,r,ans])
        }).collect::<Vec<_>>();
        arms.push(json!({"j":i,"path":&f.seq,"name":crate::wide12::label_ss(&pool.states[0],&f.seq),
            "price":f.base,"turn":matches!(f.op.run,crate::Action::EndTurn),"full":full,"rows":rows}))
    }
    json!({"support":support,"actions":pool.fronts.len(),"arms":arms,"work":w.receipt(),"ref":fuel})
 }
}
