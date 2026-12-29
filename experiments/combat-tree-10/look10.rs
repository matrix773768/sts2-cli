//! Paired public-prefix improvement. The base and challengers share a fresh
//! randomization per column. Continuations choose actions after each reveal.
use super::*;
use spire_engine::entity_input::Frame;
fn mix(mut a:u64)->u64{
    a=(a^(a>>30)).wrapping_mul(0xbf58476d1ce4e5b9);
    a=(a^(a>>27)).wrapping_mul(0x94d049bb133111eb);
    a^(a>>31)
}
fn request(x:Value)->Value {
    println!("{}",json!({"por_keys":{"look10":x}}));
    std::io::stdout().flush().unwrap();
    let mut line=String::new();std::io::stdin().read_line(&mut line).unwrap();
    serde_json::from_str(&line).unwrap()
}
#[derive(Clone)]
struct Plan{path:Vec<usize>,prior:f64,source:i32}
fn advance(d:&mut Driver,f:&Frame,a:usize)->Option<Frame>{
    let j=a.checked_sub(usize::from(f.view().masked.is_some_and(|m|m<a)))?;
    if f.native_index(j)!=Some(a){return None}
    d.vstep(f,j).ok()
}
fn simulate(mut d:Driver,mut f:Frame,plan:&Plan,cap:usize,steps:&mut usize)->Option<i32>{
    por::forget();
    let mut path=Vec::new();
    let mut turn=f.view().combat?.turn;
    for i in 0..cap{
        let v=f.view();let b=v.combat?;
        if b.turn!=turn{turn=b.turn;path.clear();por::forget();}
        let a=if i<plan.path.len(){plan.path[i]}else{
            let priorities=por::rank(v,6,&path);
            *priorities.first()?
        };
        if i==0{por::pin(v,a,true)}
        f=advance(&mut d,&f,a)?;
        *steps+=1;
        path.push(a);
        if f.view().combat.is_none()||d.environment().outcome().is_some(){
            if i+1<plan.path.len(){return None}
            return Some(if d.environment().outcome()==Some(Outcome::Death){0}else{f.view().run.hp})
        }
    }
    None
}
fn delta(s:&[i32],base:&[i32],win:f64)->(f64,f64){
    let n=base.len() as f64;
    let u=|h:i32|h as f64+if h>0{win}else{0.};
    let mut sum=0.;let mut sq=0.;
    for (&h,&k) in s.iter().zip(base){let x=u(h)-u(k);sum+=x;sq+=x*x;}
    let avg=sum/n;
    (avg,((sq/n-avg*avg).max(0.)/(n-1.)).sqrt())
}
pub(super) fn compare(root:&Driver,v:View,step:usize,choices:&[Value],base:&[usize],cfg:&Value)->(Option<Vec<usize>>,Value){
    let b=v.combat.unwrap();
    if v.menu.len()-usize::from(v.masked.is_some())<2{return(None,json!({"skip":"forced"}))}
    let num=|k:&str|cfg[k].as_u64().unwrap()as usize;
    let par=|k:&str|cfg[k].as_f64().unwrap();
    let mut plans=vec![Plan{path:base.to_vec(),prior:0.,source:-1}];
    let agreed=choices.iter().position(|x|x["actions"]==json!(base));
    let win=choices.iter().enumerate().filter_map(|(i,x)|{
        let e=&x["end"];let h=e["hp"].as_i64()?;
        (e["terminal"]==true&&h>0).then_some((h,i))
    }).max_by_key(|q|q.0);
    if let Some((h,i))=win{
        let path:Vec<usize>=serde_json::from_value(choices[i]["actions"].clone()).unwrap();
        let pick=if agreed.is_some_and(|j|choices[j]["end"]["terminal"]==true&&choices[j]["end"]["hp"]==h){None}else{Some(path.clone())};
        return (pick,json!({"skip":"win","hp":h,"index":i,"base":base,"path":path}))
    }
    if choices.len()>=2{
        let x=request(json!({"count":choices.len(),"agreed":agreed,"width":num("width")}));
        for row in x.as_array().unwrap(){
            let i=row[0].as_u64().unwrap()as usize;
            let path:Vec<usize>=serde_json::from_value(choices[i]["actions"].clone()).unwrap();
            if plans.iter().any(|p|p.path==path){continue}
            if matches!(v.menu[path[0]],DiscardPotion{..}){continue}
            plans.push(Plan{path,prior:row[1].as_f64().unwrap(),source:i as i32});
        }
    }
    if num("extra")>0{
        por::forget();
        let rank=por::rank(v,1,&[]);
        let mut taken=vec![];
        for a in rank{
            if plans.iter().any(|x|x.path[0]==a){continue}
            let key=match v.menu[a]{
                PlayCard{hand_idx,target}=>{let c=&b.hand[hand_idx];format!("{}-{}-{target:?}",c.kind,c.level)},
                DrinkPotion{potion_slot,target}=>format!("p{potion_slot}-{target:?}"),
                CombatResolveChoice{..}=>format!("resolve{a}"),
                _=>continue
            };
            if taken.contains(&key){continue}
            taken.push(key);
            plans.push(Plan{path:vec![a],prior:0.,source:-2});
            if taken.len()>=num("extra"){break}
        }
    }
    if plans.len()<2{return(None,json!({"skip":"single"}))}
    let mut steps=0;
    let salt=mix(cfg["salt"].as_u64().unwrap()^(step as u64));
    let mut outcomes=vec![vec![];plans.len()];
    let mut trials=0;
    let mut clipped=0;
    let mut best=0;
    let mut stats=vec![];
    for k in 0..num("samples"){
        let seed=mix(salt.wrapping_add((k as u64+1).wrapping_mul(0x9e3779b97f4a7c15)));
        let mut d=Driver::from_environment(root.environment().paired_world(seed));
        let f=d.observe();
        let p=f.view();
        if p.combat!=v.combat||p.menu!=v.menu||p.masked!=v.masked||p.run.deck!=v.run.deck{
            return(None,json!({"skip":"projection","steps":steps}))
        }
        let mut column=vec![];
        for plan in &plans{
            let Some(h)=simulate(d.clone(),f.clone(),plan,num("cap"),&mut steps)else{break};
            column.push(h)
        }
        por::forget();
        if column.len()!=plans.len(){clipped+=1;continue}
        for (j,h)in column.into_iter().enumerate(){outcomes[j].push(h)}
        trials+=1;
        if trials==num("pilot")||k+1==num("samples"){
            if trials<2{continue}
            let mut max=0.;best=0;stats.clear();
            for (i,plan) in plans.iter().enumerate(){
                let (diff,se)=delta(&outcomes[i],&outcomes[0],par("win"));
                let penalty=if i==0{0.}else{par("margin")+par("z")*se+if plan.source<0||agreed.is_none(){par("extra_cost")}else{0.}};
                let gain=diff+plan.prior*par("prior")-penalty;
                stats.push(json!([diff,se,penalty,gain]));
                if gain>max{max=gain;best=i}
            }
            if best==0&&trials==num("pilot")&&cfg["screen"]==true{break}
        }
    }
    if trials<num("pilot")||clipped>0{best=0}
    let chosen=(best!=0).then(||plans[best].path.clone());
    (chosen,json!({"salt":salt,"steps":steps,"n":trials,"clipped":clipped,
       "options":plans.iter().map(|p|json!([p.path,p.prior,p.source])).collect::<Vec<_>>(),
       "grid":outcomes,"stats":stats,"best":best,"agreed":agreed}))
}
