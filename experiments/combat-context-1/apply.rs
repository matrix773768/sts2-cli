// One layer only. Never read a target deep price. The decision tree has
// already made every scheduled probe and accounted for all source cash.
impl Search2<'_>{
 fn token_cx(&self,q:&Credit,spent:f64,paid:bool)->serde_json::Value{
    use serde_json::json;
    let node=&self.nodes[q.link];
    let state=self.states[node.id].s;
    let id=u64::from_le_bytes(state.x[152..160].try_into().unwrap())as usize;
    let pool=self.pool12.as_ref().unwrap();
    let s=&pool.states[id];
    let menu=node.acts.iter().map(|a|{
        let y=&pool.fronts[a.f.path as usize];
        json!([&y.seq,crate::wide12::label_ss(s,&y.seq),a.b/1000.,y.terminal,y.random,
               matches!(y.op.run,crate::Action::EndTurn),y.before.spent])
    }).collect::<Vec<_>>();
    let mut first=0;
    for (j,a)in node.acts.iter().enumerate(){if a.b<node.acts[first].b-1e-8{first=j}}
    assert!((node.acts[first].b-q.init).abs()<1e-4);
    let mut row=json!({"pub":crate::wide12::pub_ss(s),"menu":menu,"first":first,"base":q.init/1000.,
                       "via":spent+q.law.t.via/1000.});
    if paid{
        row["bills"]=json!(node.acts.iter().map(|a|a.v/1000.).collect::<Vec<_>>());
        row["deep"]=json!(node.price()/1000.);
        row["chosen"]=json!(node.win);
    }
    row
 }
 fn apply_cx(&mut self){
    use serde_json::json;
    let kind=opt_d("CX1_KIND",0);
    if kind==0{return}
    let timer=Instant::now();
    let detail=opt_d("CX1_DETAIL",0)>0;
    let mut report=vec![];
    let root=&self.nodes[0];
    let old=root.win;
    let mut prices=vec![];
    for a in &root.acts{
        let mut source=vec![];let mut need=vec![];
        let mut log=vec![];let mut mass=0.;let mut gap=0.;
        let mut debit=0.;let mut count=0;
        for (l,q)in a.kids.iter().enumerate(){
            if q.link==NIL{continue}
            let n=&self.nodes[q.link];
            if n.acts.iter().any(Move2::open){
                if n.acts.iter().all(|x|!x.need()){
                    let rec=self.token_cx(q,a.f.spent as f64,true);
                    if rec["pub"]["h"].as_array().unwrap().is_empty(){continue}
                    if !source.iter().any(|s:&serde_json::Value|s["pub"]["h"]==rec["pub"]["h"]){source.push(rec)}
                }
            }else if n.lo+1e-8<n.hi{need.push(l)}
        }
        if !source.is_empty(){
            for l in need{
                let q=&a.kids[l];let n=&self.nodes[q.link];
                let x=self.token_cx(q,a.f.spent as f64,false);
                if x["pub"]["h"].as_array().unwrap().is_empty()||source.iter().any(|s|s["pub"]["h"]==x["pub"]["h"]){continue}
                let raw=context::predict(&x,&source,kind);
                let point=(q.init+1000.*raw).clamp(n.lo,n.hi)-q.init;
                let p=q.law.t.physical;let g=q.law.p-p;
                assert!(g>= -1e-10 && p>=0. && point.is_finite());
                debit+=p*point;mass+=p;gap+=g;count+=1;
                if detail{log.push(json!([p,g,n.lo/1000.,n.hi/1000.,raw,point/1000.,x]))}
            }
        }
        if detail||count>0{
            report.push(json!([prices.len(),a.v,source.len(),count,mass,gap,debit,log,if detail{source}else{vec![]}]))
        }
        let corrected=a.v+debit;
        assert!(corrected>=a.lo-1e-4&&corrected<=a.hi+1e-4);
        prices.push(corrected);
    }
    let r=&mut self.nodes[0];r.win=0;
    for (j,p)in prices.iter().enumerate(){r.acts[j].v=*p;if *p<prices[r.win]-1e-8{r.win=j}}
    self.note_ss=json!({"before":old,"pre":r.win,"log":report,"elapsed":timer.elapsed().as_nanos()});
 }
}
