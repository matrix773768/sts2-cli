// Commit only the original option. A single external T proposal is valid for
// common simulated prefixes only as long as all observation guards still hold.
fn after7(root:&Driver,v:View,ticket:u64,path:&[usize],steps:&mut usize)->Option<(Driver,Frame)>{
    let(mut d,mut f)=visible(root,v,ticket)?;
    for &a in path{
        f=advance(&mut d,&f,a)?;*steps+=1;
        if d.environment().outcome().is_some()||f.view().combat.is_none(){return None}
    }
    Some((d,f))
}
fn same7(frame:&Frame,other:&Frame)->bool{
    let x=frame.view();let y=other.view();
    x.combat==y.combat && x.menu==y.menu && x.masked==y.masked && x.run.deck==y.run.deck
}
fn suffix7(root:&Driver,v:View,step:usize,plans:&[Plan],best:usize,salt:u64,opt:&Value,idx:&[usize],steps:&mut usize)
 ->Option<(Vec<Plan>,Value)>{
    let b=v.combat?;
    let num=|s:&str|opt[s].as_u64().unwrap()as usize;
    let mut variants=plans.to_vec();
    let key=(1u64<<58)+(ticket_fr(salt,35,step)&((1u64<<55)-1));
    let mut need=vec![];let mut refuse=vec![];
    for &i in idx {
        if need.len()>=num("probes"){break}
        let initial=&plans[i].path;
        let Some((mut c,_))=after7(root,v,key,initial,steps)else{continue};
        let f=c.observe();
        if f.view().combat?.turn!=b.turn{continue}
        let mut ok=true;
        for u in 0..2{
            let Some((mut d,_))=after7(root,v,ticket_fr(salt,31,u),initial,steps)else{ok=false;break};
            if !same7(&f,&d.observe()){ok=false;break}
        }
        if ok{need.push(i)}else{refuse.push(i)}
    }
    let mut evidence=vec![];
    if !need.is_empty(){
        let answer=request(json!({"comparison":true,"step":step,"turn":b.turn,"salt":salt,"key":key,
            "options":plans.iter().map(|p|(&p.path,p.prior,p.source)).collect::<Vec<_>>(),
            "anchor":best,"refs":need}));
        let tails:Vec<Vec<usize>>=serde_json::from_value(answer).unwrap();
        assert_eq!(tails.len(),need.len());
        let mut draws=vec![];
        for (id,p) in [(31,"survey"),(32,"hands"),(33,"pilot")]{
            for k in 0..num(p){draws.push(ticket_fr(salt,id,k))}
        }
        assert!(!draws.contains(&key));
        for (&i,tail)in need.iter().zip(tails){
            let first=&plans[i].path;
            let(mut teacher,mut head)=after7(root,v,key,first,steps)?;
            let mut refpoints=vec![];
            for &action in tail.iter().take(16){
                let full=teacher.observe();
                if full.view().combat?.turn!=b.turn{break}
                refpoints.push((full,action));
                head=advance(&mut teacher,&head,action)?;*steps+=1;
                if teacher.environment().outcome().is_some()||head.view().combat.is_none(){break}
            }
            let mut n=refpoints.len();
            for &seed in &draws{
                if n==0{break}
                let Some((mut d,mut f))=after7(root,v,seed,first,steps)else{n=0;break};
                for (j,(full,a))in refpoints[..n].iter().enumerate(){
                    if !same7(full,&d.observe()){n=j;break}
                    f=advance(&mut d,&f,*a)?;*steps+=1;
                    if d.environment().outcome().is_some()||f.view().combat.is_none(){n=j+1;break}
                }
            }
            variants[i].path.extend(tail.iter().take(n).copied());
            evidence.push(json!([i,first.len(),refpoints.len(),n,draws.len(),&variants[i].path]));
        }
    }
    Some((variants,json!({"need":need,"skip":refuse,"evidence":evidence})))
}
fn confirm7(root:&Driver,v:View,step:usize,initial:&Plan,test:&Plan,n:usize,salt:u64,steps:&mut usize)->Option<()>{
    let key=(1u64<<58)+(ticket_fr(salt,35,step)&((1u64<<55)-1));
    let h=initial.path.len();
    if test.path.len()==h{return Some(())}
    for k in 0..n{
        let (mut t,mut g)=after7(root,v,key,&initial.path,steps)?;
        let (mut d,mut f)=after7(root,v,ticket_fr(salt,34,k),&initial.path,steps)?;
        for &a in &test.path[h..]{
            if !same7(&d.observe(),&t.observe()){return None}
            f=advance(&mut d,&f,a)?;
            g=advance(&mut t,&g,a)?;*steps+=2;
        }
    }
    Some(())
}
