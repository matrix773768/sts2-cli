// Separate compact-domain experiment. The parent law has already merged
// forced continuations and retained their conditional costs. End positions
// include both winning states and the finite-life death case.
impl Search2<'_>{
 fn compact_cell_ss(&self,q:&Credit,limit:u64)->Option<serde_json::Value>{
    use serde_json::json;
    let via=q.law.t.via*0.001;
    let s=self.states[q.law.id].s;
    if s.won(){return Some(json!({"end":true,"via":via,"base":0.,"one":0.,"deep":0.}))}
    let g=self.data.p.game;
    let mut cfg=self.cfg;cfg.depth=4;cfg.fuel=limit;
    let mut uk=Search2::blank(g,s,self.data.net,cfg);
    let t=Instant::now();
    let id=uk.intern(s);
    let k=uk.price_list(id,false)?;
    uk.push(id,k,0,1.,(NIL,0),0);
    let r=&uk.nodes[0];
    let base=r.price()*0.001;let first=r.win;
    let menu=r.acts.iter().map(|a|json!([[a.f.path.to_string(),a.f.len],
        (a.f.path&255).to_string(),a.b*0.001,a.f.m.state.won(),a.f.m.draw>0,a.f.m.turn,a.f.spent])).collect::<Vec<_>>();
    let shallow=t.elapsed().as_nanos();
    for j in 0..uk.nodes[0].acts.len(){
        if uk.nodes[0].acts[j].need(){uk.expand(0,j)?;}
    }
    let one=uk.nodes[0].price()*0.001;
    let fixed=uk.nodes[0].acts[first].v*0.001;
    let g1=t.elapsed().as_nanos();let cost=uk.z.fuel;
    if uk.z.fuel<limit{uk.allocate();}
    let r=&uk.nodes[0];
    let deep=r.price()*0.001;
    let mut stop=[0.;12];uk.coverage_d(0,r.win,1.,0,false,false,&mut stop);
    assert!((stop[4..8].iter().sum::<f64>()-1.).abs()<1e-7);
    let mut at=0;let mut shield=0;let mut hand=vec![];
    for j in 0..16{
        let n=count(s.h,j);
        if n==0{continue}
        let card=g.cards[j];
        at+=i32::from(card.hit)*i32::from(n);
        shield+=i32::from(card.block)*i32::from(n);
        hand.push((j,n));
    }
    let tb=telegraph(g,&s).0;
    let attr=vec![s.x[120]as i32,s.x[18]as i32,0,tb as i32,s.x[0]as i32+s.x[1]as i32+s.x[2]as i32,
        0,at,shield,0,0,0,0,0,pile_n(s.h)as i32,pile_n(s.r)as i32,0,pile_n(s.b)as i32];
    Some(json!({"via":via,"base":base,"one":one,"deep":deep,"fixed1":fixed,"first":first,"chosen":r.win,
         "menu":menu,"pub":{"x":attr,"h":hand},"end":false,"term":stop[4],"coverage":stop,
         "work":[cost,uk.z.fuel,uk.z.commits,uk.nodes.len(),0],
         "times":[shallow,g1-shallow,t.elapsed().as_nanos()-g1]}))
 }
 fn audit_m_ss(&self){
    use std::io::Write;
    let Ok(file)=std::env::var("SS1_FILE")else{return};
    if self.pool12.is_some(){return}
    let finite=self.states[0].s.x[121]>0;
    let mut order=(0..self.nodes[0].acts.len()).filter(|&j|{
        let a=&self.nodes[0].acts[j];
        a.kids.len()>=2&&a.kids.len()<=48&&a.kids.iter().all(|q|q.law.id==q.source)
    }).collect::<Vec<_>>();
    order.sort_by(|&j,&k|self.nodes[0].acts[j].b.total_cmp(&self.nodes[0].acts[k].b));
    let mut arms=vec![];let mut holes=0;
    if order.len()>=2{
        for &j in &order[..2]{
            let a=&self.nodes[0].acts[j];
            let mut cells=vec![];let mut pos=0.;
            for q in &a.kids{
                let mut cell=self.compact_cell_ss(q,58_000_000);
                if cell.is_none(){holes+=1}
                if let Some(x)=cell.as_mut(){x["via"]=serde_json::json!(x["via"].as_f64().unwrap()+a.f.spent as f64)}
                let p=q.law.p;
                cells.push(serde_json::json!([pos,pos+p,p,pos+p/2.,cell]));pos+=p;
            }
            assert!((pos-1.).abs()<1e-9);
            arms.push(serde_json::json!({"full":true,"j":j,"name":a.f.path.to_string(),"turn":a.f.m.turn,
                 "rows":cells}))
        }
    }
    let ans=serde_json::json!({"arms":arms,"holes":holes,"finite":finite});
    writeln!(std::fs::OpenOptions::new().append(true).create(true).open(file).unwrap(),"{}",ans).unwrap()
 }
}
