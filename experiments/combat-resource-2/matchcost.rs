
const DOMAIN:u64=0x526573322d636f6e;
fn quote(root:&Driver,v:View,path:&[usize],seed:u64,steps:&mut usize)->Option<i32>{
    let(d,f)=board2(root,v,seed);
    let y=simulate(d,f,&Plan{path:path.to_vec(),prior:0.,source:-3},112,steps);
    por::forget();y
}
fn price(root:&Driver,v:View,salt:u64,aa:&[usize],a:&[i32],bb:&[usize],n:usize)->Value{
    let mut steps=0;let mut pilot=vec![];let mut l=vec![];let mut r=vec![];
    for k in 0..10{
        let Some(h)=quote(root,v,bb,key2(salt,k,0),&mut steps)else{break};
        pilot.push(h)
    }
    for k in 0..n{
        let key=key2(salt,k,DOMAIN);
        let Some(x)=quote(root,v,aa,key,&mut steps)else{break};
        let Some(y)=quote(root,v,bb,key,&mut steps)else{break};
        l.push(x);r.push(y)
    }
    let mut out=json!({"pilot":pilot,"test":[l,r],"steps":steps,"ok":false});
    if l.len()==n&&pilot.len()==10{
        let (d,se)=delta(&r,&l,46.);
        out["discover"]=json!(delta(&pilot,a,46.));out["confirm"]=json!([d,se]);
        out["ok"]=json!(d>0.6+0.2*se);
    }
    out
}
fn compatible(p:&Item2,r:&Item2)->bool{
    p.tail==r.tail&&p.tgt==r.tgt&&p.left>r.left
}
fn deletion(p:&Item2,r:&Item2)->bool{
    if p.words.len()+1!=r.words.len(){return false}
    (0..p.words.len()).any(|i|p.words[..i]==r.words[..i]&&p.words[i..]==r.words[i+1..])
}
fn choose2(root:&Driver,v:View,step:usize,plans:&[Plan],best:usize,grid:&[Vec<i32>],
    choices:&[Value],salt:u64,s:&Value,paid:&mut usize,path:&mut Vec<usize>)->Option<Value>{
    let mode=s["mode"].as_str().unwrap();
    let aa=&plans[best].path;
    if mode=="force"{
        if step!=count2(s,"at",0){return None}
        assert_eq!(json!(aa),s["aa"]);
        if s["b"]==true{*path=serde_json::from_value(s["bb"].clone()).unwrap()}
        return Some(json!({"phase":"forced","aa":aa,"bb":s["bb"],"committed":path}))
    }
    let panel=mode=="panel";
    assert!(panel||mode=="live");
    let style=s["style"].as_str().unwrap_or("match2");
    if *paid>=count2(s,"limit",99)||v.combat?.choice.is_some()||legal2(v).is_empty(){return None}
    let (pool,nodes,stops)=makepool(root,v,plans,best,choices,salt,count2(s,"nodes",80));
    if pool.is_empty(){return Some(json!({"phase":"empty","nodes":nodes,"stops":stops}))}
    let anchor=pool.iter().position(|x|x.path==*aa);
    let source=(0..pool.len()).filter(|&i|pool.iter().any(|p|p.path!=*aa&&compatible(p,&pool[i])))
        .max_by_key(|&i|(Some(i)==anchor,pool[i].old,pool[i].score,-pool[i].left,std::cmp::Reverse(i)));
    let wide=(0..pool.len()).filter(|&i|pool[i].path!=*aa)
        .max_by_key(|&i|(pool[i].score,!pool[i].covered,pool[i].left,std::cmp::Reverse(i)));
    let mut trace=vec![];let mut gain=[0;3];
    let n=count2(s,"probes",10);
    let mut proposals=vec![("wide",wide)];
    if let Some(idx)=source{
        let r=&pool[idx];
        if panel||matches!(style,"match1"|"match2"|"demand"){
            (trace,gain)=demand2(root,v,r,salt,n,if !panel&&style=="match1"{1}else{2});
        }
        for name in ["match1","match2","supply","demand","delay"]{
            let mut best_score=None;let mut winner=None;
            for (i,p) in pool.iter().enumerate(){
                if p.path==*aa||!compatible(p,r){continue}
                let k=(p.left-r.left).min(if name=="match1"{1}else{2})as usize;
                if name=="delay"&&(Some(idx)!=anchor||!deletion(p,r)){continue}
                if matches!(name,"match1"|"match2"|"demand")&&gain[k]==0{continue}
                let supply=if name=="demand"{0}else{(p.score-r.score)as i64*n as i64};
                let want=if matches!(name,"supply"|"delay"){0}else{gain[k]};
                let rank=(supply+want,!p.covered,-p.left);
                if best_score.is_none_or(|x|rank>x){best_score=Some(rank);winner=Some(i)}
            }
            proposals.push((name,winner))
        }
    }
    let mut priced=std::collections::BTreeMap::new();let mut methods=json!({});
    for (name,winner) in proposals{
        if !panel&&name!=style{continue}
        let Some(i)=winner else{continue};
        let rec=priced.entry(i).or_insert_with(||price(root,v,salt,aa,&grid[best],&pool[i].path,count2(s,"confirm",8)));
        methods[name]=json!({"j":i,"quote":rec});
        if !panel&&rec["ok"]==true{*path=pool[i].path.clone()}
    }
    if !priced.is_empty(){*paid+=1}
    let menu=pool.iter().map(|p|json!({"path":p.path,"words":p.words,"charge":p.charge,"left":p.left,"score":p.score,
        "old":p.old,"covered":p.covered,"shape":p.shape,"target":p.tgt,"event":p.tail})).collect::<Vec<_>>();
    Some(json!({"phase":"trial","at":step,"pool":menu,"anchor":anchor,"source":source,"methods":methods,
        "gain":gain,"probe":trace,"committed":path,"aa":aa,"nodes":nodes,"stops":stops,"shape":form(v),
        "original":choices.iter().map(|x|&x["actions"]).collect::<Vec<_>>()}))
}
pub(super) fn offline(d:&Driver,note:&mut Value,_ticket:u64){
    let q=&mut note["resource"];let mut t=d.clone();let f=t.observe();let mut steps=0;
    let mut values=vec![];
    for k in ["aa","bb"]{
        let p=Plan{path:serde_json::from_value(q[k].clone()).unwrap(),prior:0.,source:-3};
        let h=simulate(t.clone(),f.clone(),&p,112,&mut steps);por::forget();
        values.push(h)
    }
    q["offline"]=json!(values)
}
