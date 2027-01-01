// All projected problems use exactly the same integer wire format.
// Physical scoring is out of process. A row exposed before dealing asks for
// expectation; a row with a visible hand asks for one firm prefix.
fn run(line:&str){
    let mut fields=line.split_ascii_whitespace();
    macro_rules! next {()=>{fields.next().unwrap().parse().unwrap()}}
    let mut engine=Engine::default();
    let ncard:usize=next!();
    assert!(ncard<=K);
    engine.energy=next!();engine.weak=next!();engine.frail=next!();engine.dex=next!();
    engine.dual=next!();engine.detail=next!();engine.draws=next!();
    engine.horizon=next!();engine.tail=next!();engine.intercept=next!();
    engine.frozen=next!();engine.blur=next!();engine.samples=next!();engine.shift=next!();
    engine.cache=next!();engine.limit=next!();engine.vanish=next!();
    for _ in 0..ncard{
        engine.cards.push(Card{cost:next!(),hit:next!(),block:next!(),count:next!(),expose:next!(),power:next!(),
            burn:next!(),draw:next!(),pin:next!(),area:next!(),conditional:next!(),bill:next!(),temporary:next!()})
    }
    for _ in 0..engine.horizon{
        engine.schedule.push(([next!(),next!()],[next!(),next!()],next!()))
    }
    engine.prepare();
    let reverse:bool=next!();
    if reverse{engine.shift=65535-engine.shift}
    let mode=fields.next().unwrap();
    let stock=Stock{a:next!(),b:next!(),top:next!(),bot:next!()};
    let body=Body{hp:[next!(),next!()],v:[next!(),next!()],power:next!(),z:next!()};
    match mode{
        "deal"=>{
            let d=engine.deal(stock,next!(),engine.samples);
            for (h,z,p)in d.iter(){println!("D {h} {} {} {} {p:.17}",z.b,z.top,z.bot)}
        },
        "loop"=>{
            let mut hp=vec![body.hp];
            while let Some(x)=fields.next(){hp.push([x.parse().unwrap(),next!()])}
            if reverse{hp.reverse()}
            for pair in hp{
                roll(&mut engine,Room{stock,g:Body{hp:pair,..body}})
            }
        },
        "cost"=>{
            let due=engine.pre(Room{stock,g:body},engine.detail);
            println!("V {due:.12} {} {} {} {}",engine.aborted,engine.visits,engine.trials,engine.memo.len())
        },
        "act"=>{
            let mut s=engine.open(body,next!(),stock);
            s.e=next!();s.d=next!();s.shield=[next!(),next!()];
            let q=engine.pick(s,engine.detail,true);
            println!("A {} {} {:.12} {} {} {}",q.action.word,q.pin,q.value,q.paid,engine.aborted,engine.visits)
        },
        _=>panic!("unsupported query")
    }
    assert!(fields.next().is_none());
    println!(".")
}
// Traverse all public states of the chosen policy, without holding any
// reference price in the planner process. Independent reader replays actions.
fn roll(e:&mut Engine,r:Room){
    let t=Instant::now();let mut frontier=BTreeMap::from([(r,1.0f64)]);
    let mut sum=0.;let mut done=0.;let mut count=0;
    let key=format!("{}.{}",r.g.hp[0],r.g.hp[1]);
    let mut prev=e.visits;
    while !frontier.is_empty(){
        let mut visible=BTreeMap::<(u8,Hand),f64>::new();
        for (r,p)in std::mem::take(&mut frontier){
            assert!((r.g.z as usize)<e.schedule.len());
            for &(h,t,w)in e.deal(r.stock,5,0).iter(){
                *visible.entry((0,e.open(r.g,h,t))).or_default()+=p*w
            }
        }
        while let Some(((turn,s),mass))=visible.pop_first(){
            let q=e.pick(s,e.detail,true);
            assert!(!e.aborted);
            let g=s.room.g;let m=q.action;let left=m.left(g.hp);
            count+=1;
            sum+=q.paid as f64*mass;
            println!("P {key} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {:.16e} {} {} {} {:.10}",
                g.z,g.hp[0],g.hp[1],g.v[0],g.v[1],g.power,s.shield[0],s.shield[1],s.h,
                s.room.stock.a,s.room.stock.b,s.room.stock.top,s.e,s.d,turn,mass,m.word,q.pin,q.paid,q.value);
            if left==[0;2]{done+=mass;continue}
            if m.end==0{
                *frontier.entry(m.after(s)).or_default()+=mass;
            }else{
                let j=m.end as usize-1;
                let mut a=s.room.stock;a.a-=m.gone;
                let mut u=Hand{h:s.h-m.used,d:s.d+m.block,e:m.e,shield:m.shield,
                    room:Room{stock:a,g:Body{hp:left,power:m.power,v:m.v,z:g.z}},expire:0};
                if e.cards[j].pin{
                    if q.pin>0{u.room.stock.pin(q.pin as usize-1)}
                    *visible.entry((3-u.e,u)).or_default()+=mass;
                }else{
                    if a.b==0{a.b=a.a-e.recycled(u.h)-one(j)}
                    if a.b==0{*visible.entry((3-u.e,u)).or_default()+=mass;continue}
                    for &(plus,b,p) in e.deal(a,1,0).iter(){
                        u.room.stock=b;
                        *visible.entry((3-u.e,Hand{h:u.h+plus,..u})).or_default()+=mass*p;
                    }
                }
            }
        }
    }
    assert!((done-1.).abs()<1e-8);
    println!("S {key} {count} {sum:.15} {done:.15} {} {} {} {} {}",e.visits-prev,e.memo.len(),e.trials,e.kept,t.elapsed().as_nanos());
}
