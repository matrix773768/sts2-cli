// Same-state microbench. The timed calls have no serialization or network.
// The caller is the live W0 search. Five independent scratch areas.
thread_local! {
    static SERIAL:std::cell::Cell<usize>=const{std::cell::Cell::new(0)};
    static SAMPLE:std::cell::RefCell<Vec<State>>=const{std::cell::RefCell::new(Vec::new())};
}
fn mu_status(p:&mut Propose,s:State)->Option<(Front,bool,bool)>{
    let n=SERIAL.get();
    if n%8==3 { SAMPLE.with_borrow_mut(|v|v.push(s)); }
    SERIAL.set(n+1);
    run_status(p,s)
}
fn equal_m(x:Front,y:Front){
    assert!(x.m==y.m && x.path==y.path && x.len==y.len && x.spent==y.spent && x.turns==y.turns && x.carry==y.carry);
}
fn compare_menus(g:&Game,initial:State){
    let mut w:Vec<_>=(0..5).map(|_|Propose::new(g,initial)).collect();
    let total=SERIAL.replace(0);
    let states=SAMPLE.take();
    println!("I {total} {}",states.len());
    for (n,s) in states.into_iter().enumerate(){
        let mut values=[[0u64;3];5];let mut anchors=[None;5];
        let mut menus=[Vec::new(),Vec::new()];
        let mut flags=[false;2];let mut slow=[false;2];
        for off in 0..5{
            let j=(n+off)%5;
            let p=&mut w[j];p.active_reuse=j==2||j==4;p.can_share=false;
            let nodes=p.w.nodes;let edges=p.w.edges;
            let t=Instant::now();
            if j==0{anchors[j]=cheap10(p,s)}
            else if j<=2{
                let (f,free,rare)=run_status(p,s).unwrap();anchors[j]=Some(f);
                flags[j-1]=free;slow[j-1]=rare;
            }else{
                let list=inventory(p,s,2,180).unwrap();
                anchors[j]=Some(list[0]);menus[j-3]=list;
            }
            values[j]=[t.elapsed().as_nanos() as u64,p.w.nodes-nodes,p.w.edges-edges];
        }
        assert_eq!(slow[0],slow[1]);assert_eq!(flags[0],flags[1]);
        assert_eq!(flags[0],!forced_only(&s)&&menus[0].len()>1);
        assert_eq!(menus[0].len(),menus[1].len());
        for (a,b) in menus[0].iter().zip(menus[1].iter()){equal_m(*a,*b)}
        for x in anchors{equal_m(x.unwrap(),menus[0][0])}
        assert_eq!(values[0][1..],values[2][1..]);
        assert_eq!(values[0][1..],values[4][1..]);
        print!("V {} {} {} {}",code10(s),slow[0] as u8,flags[0] as u8,menus[0].len());
        for x in values.into_iter().flatten(){print!(" {x}")}
        println!();
    }
}
