// Evaluate the whole pending move before the next decision. The returned
// label excludes the known fragment fee. No engine, policy or tape queries
// for a real hidden suffix are possible across this interface.
fn suffix(p:&mut Propose, cache:&mut HashMap<State,Front>, f:Front,
          stream:&mut Stream) -> Option<u32> {
    let mut s=draw(p.game,f.m,&mut p.w,stream);
    let mut paid=0;
    for _ in 0..64 {
        if s.won(){return Some(paid)}
        if telegraph(p.game,&s).0 > 170 {return None}
        let a=if let Some(&v)=cache.get(&s){v}else{
            let v=cheap10(p,s)?;
            if cache.len()<24000 {cache.insert(s,v);}
            v
        };
        paid+=a.spent;
        s=draw(p.game,a.m,&mut p.w,stream);
    }
    if s.won(){Some(paid)}else{None}
}
fn feature(g:&Game,f:Front)->Feature{
    let mut x=numeric(g,f.m,read_acc(g,&f.m.state,f.carry,true));
    x[..40].copy_from_slice(&basis(|b|b.ctx));
    x
}
fn verify_word(g:&Game,s:State,f:Front){
    let (v,c)=advance(g,s,&path9(f),true);
    assert!(v==f.m && c==u64::from(f.spent));
    let q=boundary(g,s,f);
    assert!(q.len==f.len && q.path==f.path && q.m==f.m && q.spent==f.spent);
}
fn checked(g:&Game,s:State,menu:&[Front]){
    let anchor=cheap10(&mut Propose::new(g,s),s).unwrap();
    let f=menu[0];
    assert!(anchor.len==f.len && anchor.path==f.path && anchor.m==f.m && anchor.spent==f.spent);
    for (j,&a) in menu.iter().enumerate(){
        verify_word(g,s,a);
        assert!(menu[..j].iter().all(|b|b.m!=a.m || b.spent!=a.spent));
    }
}
fn lesson(g:&Game,s:State,x:&mut Tokens,out:&mut impl Write){
    let id:u32=num(x);
    let salt:u64=num(x);
    let width:usize=num(x);
    let n:u64=num(x);
    let max_phases:usize=num(x);
    let mut journey=stream(0,salt,0);
    let mut coins=stream(0,salt^0x6db176b0,0);
    let mut p=Propose::new(g,s);
    let mut cache=HashMap::default();
    let mut t=s;
    for phase in 0..max_phases {
        let Some(menu)=inventory(&mut p,t,width-1,180) else {println!("U {id} {phase}");break};
        checked(g,t,&menu);
        let m=menu.len();
        let idx=if id%3==0 || phase>3 || m==1 {0} else {journey.below(m as u64) as usize};
        let ticket=coins.word();
        let mut done=0;
        let mut tried=0;
        let mut cost=0;
        let mut dropped=0;
        let parent=parent_features(g,t);
        let mut probe=Vec::new();
        let mut best=u32::MAX;
        // The two exploratory tickets decide allocation only. Do not reuse them
        // in the regression target. Close, unstable and random arms get extra.
        for &f in &menu{
            if m==1 || f.m.state.won(){probe.push(None);continue}
            let mut a=[None;2];
            for i in 0..2{
                a[i]=suffix(&mut p,&mut cache,f,&mut stream(i as u64,ticket^0xb49130,12));
                tried+=1;
                dropped+=a[i].is_none() as usize;
            }
            let v=a[0].zip(a[1]).map(|(a,b)|(a+b+2*f.spent,a.abs_diff(b)));
            if let Some((q,_))=v{best=best.min(q);}
            probe.push(v)
        }
        for (j,&f) in menu.iter().enumerate(){
            if m==1 || f.m.state.won(){continue}
            let near=probe[j].is_none_or(|(q,d)|q<=best.saturating_add(4)||d>=6);
            let budget=if near || coins.below(5)==0 {2*n}else{n};
            let mut total=0;
            let mut ok=true;
            for i in 0..budget{
                tried+=1;
                if let Some(y)=suffix(&mut p,&mut cache,f,&mut stream(i,ticket,12)){total+=y;}
                else{ok=false;dropped+=1;}
            }
            if !ok{continue}
            let x=feature(g,f);
            let mut extra=x;
            extended(g,f.m,&mut extra);
            for v in [id as f32,phase as f32,j as f32,budget as f32,f.spent as f32,total as f32]
                      .iter().chain(&parent[341..]).chain(&x).chain(&extra[40..136]){
                out.write_all(&v.to_le_bytes()).unwrap();
            }
            done+=1;
            cost+=budget;
        }
        let q=menu[idx];
        println!("L {id} {phase} {m} {done} {cost} {tried} {dropped} {idx} {} {} {} {} {} {}",
                 q.path,q.len,q.spent,q.m.draw,u8::from(q.m.turn),ticket);
        t=draw(g,q.m,&mut p.w,&mut journey);
        if t.won(){break}
    }
    out.flush().unwrap();
}
