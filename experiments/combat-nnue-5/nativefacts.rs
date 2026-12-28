use crate::facts5::{Facts,pair,name};
fn int(q:&V)->i32{q.as_i64().expect("numeric")as i32}
fn ar(v:&V)->&Vec<V>{v.as_array().unwrap()}
fn txt(q:&V)->&str{q.as_str().unwrap()}
fn compound(v:&V)->u32{name(&v.to_string())}
fn nc(r:&mut Facts,c:&V,z:u32,pos:u32,count:i32,kept:bool){
    let id=txt(&c["kind"]);
    let mut variant=if kept{1}else{0};
    for (j,a)in ["cost_modifiers","enchantments","variables","replay","affliction","keywords","tags"].into_iter().enumerate(){
        let x=&c[a];
        if x.as_array().is_some_and(|t|t.is_empty()) || x=="None"||x=="CardTags(0)"||x==0{continue}
        variant=pair(variant,compound(x));
        r.term(1,5100+j as u32,pair(variant,name(id)),count as f32);
    }
    let target=match txt(&c["target"]){"Self_"|"Self"|"None"=>0,"Enemy"=>1,"AllEnemies"=>2,x=>name(x)};
    r.card(z,pos,id,count,int(&c["level"]),int(&c["cost"]),int(&c["base_cost"]),int(&c["damage"]),int(&c["block"]),target,variant);
    r.term(2,5200+z,name(txt(&c["card_type"])),count as f32/4.);
    if kept{r.term(2,5300+z,target,count as f32)}
}
fn native_facts(z:&V,mem:&V,kind:&str,source:&str,tgt:i32)->Facts{
    assert!(z["terminal"].is_null());
    let mut r=Facts::new();
    r.hero(true,int(&z["hp"]),int(&z["max_hp"]),int(&z["energy"]),int(&z["block"]),int(&z["round"]));
    r.pending(kind,int(&mem["owed"]),source,tgt);
    r.scalar(36,int(&z["max_energy"]),3.);
    r.scalar(37,int(&z["stars"]),5.);
    r.scalar(38,int(&z["turn"]),5.);
    r.term(0,5600,name(txt(&z["phase"])),1.);
    for (j,v) in ar(&mem["counters"]).iter().enumerate(){r.scalar(220+j as u32,int(v),5.)}
    for (j,v) in ar(&z["enemies"]).iter().enumerate(){
        let n=txt(&v["kind"]);let n=n.strip_prefix("MonsterId(\"").and_then(|s|s.strip_suffix("\")")).unwrap_or(n);
        let intent=&v["attack"];let mut dmg=0;let mut hits=0;
        if !intent.is_null(){dmg=int(&intent[0]);hits=int(&intent[1])}
        let j=j as u32;let id=name(n);
        let ph=compound(&v["visible_intents"]);
        r.enemy(j,id,int(&v["hp"]),int(&v["max_hp"]),int(&v["block"]),dmg,hits,ph);
        r.term(0,5700+j,compound(&v["previous_intent"]),1.);
        r.term(0,5800+j,compound(&v["intent"]),1.);
        r.term(2,5900+j,pair(ph,int(&v["consecutive"])as u32),1.);
        let hit=int(&mem["hits"][j as usize][1]);
        r.term(0,6000+j,0,hit as f32/3.);
        for p in ar(&v["powers"]){r.power(11+j,txt(&p[0]),int(&p[1]),pair(id,ph))}
    }
    for p in ar(&z["powers"]){
        let k=txt(&p[0]);if k!="TheBomb"{r.power(10,k,int(&p[1]),0)}
    }
    for a in ar(&mem["bombs"]){r.bomb(int(&a[0]),int(&a[1]))}
    for (j,p)in ar(&z["potions"]).iter().enumerate(){r.thing(8,txt(p),None,int(&z["potion_slots"][j])as u32)}
    for (j,p)in ar(&z["relics"]).iter().enumerate(){r.thing(9,txt(&p[0]),p[1].as_i64().map(|x|x as i32),j as u32)}
    for (j,key)in ["hand","bag","discard","exhaust","play","top","bottom"].into_iter().enumerate(){
        for(i,k) in ar(&z[key]).iter().enumerate(){
            if j==1{nc(&mut r,&k[0],1,0,int(&k[1]),false)}
            else{nc(&mut r,k,j as u32,i as u32+1,1,j==0 && ar(&mem["retained"]).iter().any(|v|int(v)as usize==i))}
        }
    }
    let q=&z["choice"];
    if !q.is_null(){
        let k=compound(&q["kind"]);r.term(0,6200,k,1.);
        r.scalar(242,int(&q["min"]),3.);r.scalar(243,int(&q["max"]),3.);
        r.value(244,if q["skip"]==true{1.}else{0.});
        r.term(0,6300,compound(&q["picked"]),1.);
        for (j,o)in ar(&q["options"]).iter().enumerate(){
            if !o[2].is_null(){nc(&mut r,&o[2],7,1+j as u32,1,false)}
            r.term(1,6400+j as u32,compound(o),1.);
        }
    }
    r
}
fn nrow(z:&V)->Facts{
    if z["z"].is_null(){assert!(matches!(txt(&z["kind"]),"win"|"dead"));return Facts::default()}
    native_facts(&z["z"],&z["mem"],txt(&z["kind"]),txt(&z["source"]),int(&z["target"]))
}
fn emit_native(path:&str){
    let mut sink=std::io::BufWriter::new(std::fs::File::create_new(path).unwrap());
    let mut ct=0;
    for line in std::io::stdin().lock().lines(){
        let v:V=serde_json::from_str(&line.unwrap()).unwrap();
        for a in ar(&v){nrow(a).write(&mut sink);ct+=1}
    }
    sink.flush().unwrap();println!("{ct}");
}
