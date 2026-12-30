// Restricted one-turn solver. Paid prefixes are pruned by nonnegative paid
// cost. Every tested child invokes edge(), including the source hand(s).
type LabelSS=(String,i32,i32,i32,usize);
fn search_ss(p:&Position,left:usize,steps:&mut usize,w:&mut Work,
    advice:&[LabelSS],path:&mut Vec<usize>,saved:&mut Vec<LabelSS>,enable:bool,priority:u8)->bool{
    if *steps==0{return false}
    let b=board(&p.s);
    let deficit=(por9::incoming(&b)-b.block).max(0);
    let mut pool:Vec<(i32,usize,Binding,Option<LabelSS>)>=vec![];
    let mut addr=BTreeMap::new();
    for q in menu(&p.s){
        let (id,rate)=match q.run{
            Action::EndTurn=>(enable.then(||("".to_owned(),0,0,-1,0)),1000000),
            Action::PlayCard{hand_idx,target} if left>0=>{
                let a=&b.hand[hand_idx];
                let label=if enable{
                    let ord=addr.entry((&a.kind,a.level,a.cost,target)).or_insert(0usize);
                    let k=(a.kind.to_string(),a.level as i32,a.cost,target.map_or(-1,|v|v as i32),*ord);
                    *ord+=1;Some(k)
                }else{None};
                let v=por9::hit(a,&b,None).max(0);
                let block=if a.block<=0{0}else{(a.block+por9::power(&b.powers,"Dexterity")).max(0)};
                let lethal=if v>0&&v>=por9::hp(&b){100000}else{0};
                (label,lethal+100*block.min(deficit)+v*2-a.cost)
            },
            _=>continue
        };
        pool.push((rate,q.index,q,id));
    }
    pool.sort_by_key(|a|(-a.0,a.1));
    if !advice.is_empty(){
        if let Some(t)=pool.iter().position(|x|x.3.as_ref()==advice.first()){
            // In the second policy try the current turn's free stop first.
            let first=if priority==2 && t>0 && pool[0].0==1000000{1}else{0};
            if t>first{let x=pool.remove(t);pool.insert(first,x)}
        }
    }
    for (_,i,q,id)in pool{
        if *steps==0{break}
        *steps-=1;
        let a=edge(w,p,&q,None,0.).unwrap();
        if a.pos.spent>0.{continue}
        let ok=match a.stop{
            Some("start")=>!a.pos.s.is_over&&hp(&a.pos)>0,
            Some(_)=>false,
            None if a.pos.s.is_over=>a.pos.s.player_won,
            None if a.pos.s.pending_choice.is_some()||matches!(q.run,Action::EndTurn)=>false,
            None=>{
                let rest=if !advice.is_empty()&&id.as_ref()==advice.first(){&advice[1..]}else{&[]};
                search_ss(&a.pos,left-1,steps,w,rest,path,saved,enable,priority)
            }
        };
        if ok{path.push(i);if let Some(k)=id{saved.push(k)}return true}
    }
    false
}
pub fn order_ss(rows:&[(f64,f64,f64,f64,Position)],n:usize,inspect:bool)->V{
    let mut tests=vec![];
    let mut arms=vec![];
    for lim in [4,6,8,12,16,24]{
        for policy in [0,1,2]{arms.push((lim,policy))}
    }
    for rep in 0..=n{
        let mut ids=(0..arms.len()).collect::<Vec<_>>();
        let size=ids.len();
        ids.rotate_left((rep*7)%size);
        if rep%2==1{ids.reverse()}
        for idx in ids{
            let (lim,policy)=arms[idx];
            let start=std::time::Instant::now();
            let mut w=Work::default();w.inspect=inspect;
            let mut plans=vec![Vec::new();rows.len()];
            let mut visited=vec![0;rows.len()];
            let mut hints:Vec<LabelSS>=vec![];
            let mut order=(0..rows.len()).collect::<Vec<_>>();
            order.sort_by(|&i,&j|rows[j].2.total_cmp(&rows[i].2));
            for &j in &order{
                let mut p=rows[j].4.clone();
                if p.s.is_over{continue}
                p.spent=0.;
                let mut left=lim;
                let mut script=Vec::new();
                let ok=search_ss(&p,3,&mut left,&mut w,&hints,&mut plans[j],&mut script,policy>0,policy);
                visited[j]=lim-left;
                if ok{
                    plans[j].reverse();
                    if !script.is_empty(){script.reverse();hints=script}
                }
            }
            let cost=start.elapsed().as_nanos();
            assert_eq!(visited.iter().sum::<usize>()as u64,w.general+w.math);
            if rep>0{tests.push(json!([rep,lim,policy,cost,visited,plans,w.checks]))}
        }
    }
    json!(tests)
}
