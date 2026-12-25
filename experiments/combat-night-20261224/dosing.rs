
// Input is the public root vector and visible outcomes in the *already searched*
// prefix. The only output is the budget ceiling for further actual native steps.
// No scoring, selection or replacement rule in this layer.
pub(super) fn pick_cap(base:&Origin,items:&[Value],upper:usize,method:usize,price:usize)->(usize,Value){
    assert!(RATES.contains(&(upper as i32)) && upper>=192);
    let start=Instant::now();
    let mut low=i32::MAX;let mut high=i32::MIN;let mut wins=0;let mut settled=0;
    for row in items{
        let x=&row["end"];let h=x["hp"].as_i64().expect("public health") as i32;
        if x["terminal"]==true{settled+=1;wins+=i32::from(h>0);}
        else{low=low.min(h);high=high.max(h);}
    }
    if low>high{low=base.hp;high=base.hp;}
    let state=[base.legal,base.foes,base.hand,base.e,base.threat,base.life,base.pots,base.hp,
               items.len()as i32,settled,wins,high-low,high-base.hp,low-base.hp];
    let mut net=[0i64;14];let min=if matches!(method,31|33){128}else{192};
    for &i in ROOTS.iter(){
        let mut node=NODES[i as usize];
        while node[0]!=-1{
            let dir=2+usize::from(state[node[0]as usize]>node[1]);
            node=NODES[node[dir]as usize];
        }
        let data=&FC[node[1]as usize];
        for k in 0..14{
            net[k]+=data[k]as i64 * 16 - price as i64 * data[k+14]as i64;
        }
    }
    let mut cost=0;let mut max=i64::MIN;
    for (k,&rate)in RATES.iter().enumerate(){
        let b=rate as usize;
        if b>=min && b<=upper && net[k]>max{max=net[k];cost=b;}
    }
    assert!(cost>=min && cost<=upper);
    let dur=por::ns(start);
    (cost,json!([cost,price,state,net,dur]))
}
