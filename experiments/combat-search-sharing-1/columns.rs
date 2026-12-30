// A diagnostic-only complete common-ticket table. The actual online
// decision engine only consumes (and is charged for) requested comparisons.
fn columns_ss(q:&V,start:kernel9::Position)->Res<V>{
    let mut pool=wide12::Store::new(start,false,false,false);
    pool.prices(0,true)?;
    let seed=q["step_d"].as_u64().unwrap();let mut stages=vec![];
    for(stage,n)in [24,48,64,96,96].into_iter().enumerate(){
        let mut rows=vec![];let mut times=vec![];
        for k in 0..n{
            let ticket=if stage<3{(seed^(stage as u64*4451)^(k as u64*9973))^0xb185ef235b0479ab}
                else{0xa748347532000000^((stage as u64-3)<<28)^(seed<<18)^((k as u64)<<10)};
            let mut row=vec![];let mut fees=vec![];
            for i in 0..pool.fronts.len(){
                let tick=Instant::now();let before=pool.steps;
                row.push(pool.sample(i,ticket));
                fees.push([ns(tick),(pool.steps-before)as u64]);
            }
            rows.push(row);times.push(fees)
        }
        stages.push((rows,times))
    }
    Ok(json!({"stages":stages,"menu":pool.fronts.iter().map(|f|&f.seq).collect::<Vec<_>>() }))
}
