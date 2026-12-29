// An extra, read-only valuation called strictly AFTER solve and correction.
// H uses POR12, M uses the same POR3+G1 continuation as correction12. Encoded
// unlimited-life M uses accumulated payment, never a fictitious remaining HP.
impl Search2<'_>{
 fn prices_d(&mut self)->serde_json::Value{
    let n=opt_d("D2_PRICE",0);
    let finite=self.states[0].s.x[121]!=0;
    if n==0{return serde_json::Value::Null}
    let path=std::env::var("D2_SEED_FILE").unwrap();
    let base=std::fs::read_to_string(path).unwrap().parse::<u64>().unwrap();
    let g=self.data.p.game;
    let fronts=self.nodes[0].acts.iter().map(|a|a.f).collect::<Vec<_>>();
    let mut w=Work::default();let mut stats=PorStats::default();
    let mut memo=HashMap::<State,Front>::default();
    let mut extended=self.pool12.as_mut();
    let mut quote=|i:usize,salt:u64|->Option<i64>{
        if let Some(pool)=extended.as_mut(){
            assert!(finite);
            return pool.sample(fronts[i].path as usize,salt).map(i64::from)
        }
        let mut rs=stream(0,salt,0);let mut f=fronts[i];let mut paid=0;
        for _ in 0..96{
            paid+=i64::from(f.spent);
            let y=draw(g,f.m,&mut w,&mut rs);
            if y.won(){return Some(if finite{i64::from(y.x[120])}else{paid})}
            if let Some(&q)=memo.get(&y){f=q;continue}
            if telegraph(g,&y).0>170{return None}
            let m=por_plan(&mut self.data.p,y,3,&mut stats)?;
            let mut low=i64::MAX;
            for u in m{
                let grade=if u.m.state.won(){0}else{self.data.net.bill(g,u)};
                let b=grade+u.spent as i64*1000;
                if b<low{low=b;f=u}
            }
            if low==i64::MAX{return None}
            if memo.len()<80000{memo.insert(y,f);}
        }
        None
    };
    let mut grid=Vec::new();
    for k in 0..n{
        let salt=base^(k*0x124682f);
        grid.push((0..fronts.len()).map(|i|quote(i,salt)).collect::<Vec<_>>());
    }
    serde_json::json!([finite,base,grid])
 }
}
