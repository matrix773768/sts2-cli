// Read-only inspection after choosing. Follow the frozen policy under
// the entire stored law, accounting separately for win and G1 frontier.
fn inspect_t(tree:&TreeT){
    let mut terms=[0.;5];let mut leaves=[0.;5];let mut inflow=[0.;5];
    let mut transfers=[0.;5];let mut turns=0.;let mut events=0.;let mut only=0.;let mut force=0.;
    let mut sum=0.;let mut pending=vec![(0usize,1.)];
    while let Some((k,p))=pending.pop(){
        let node=&tree.nodes[k];let d=node.level;
        inflow[d]+=p;
        let a=&node.acts[node.win];
        if a.kind==0{
            leaves[d]+=p;sum+=p*a.base;
        }else{
            sum+=p*a.f.spent as f64*1000.;
            if a.kind==3{terms[d]+=p;continue}
            transfers[d]+=p;
            for (b,next) in &a.children{
                let u=p*b.p;
                sum+=u*b.fee;turns+=u*b.turn;events+=u*b.events;only+=u*b.single;force+=u*b.forced;
                if let Some(i)=*next{pending.push((i,u))}else{terms[d+1]+=u}
            }
        }
    }
    assert!((leaves.iter().sum::<f64>()+terms.iter().sum::<f64>()-1.).abs()<1e-8);
    assert!((sum-tree.nodes[0].min()).abs()<1e-4);
    print!("L");
    for v in inflow.iter().chain(&terms).chain(&leaves).chain(&transfers).chain(&[turns,events,only,force,sum]){
        print!(" {}",scaled_t(*v))
    }
    println!();
}
