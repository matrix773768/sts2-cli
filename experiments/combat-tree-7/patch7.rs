// Enumerate the true observation boundary of a committed segment. No hidden
// seed, RNG or future-realization information is accepted by this command.
// Scores are for scheduling only. They may be missing, never evidence.
fn patch7(g:&Game,_initial:State,net:&Net,x:&mut Tokens){
    let cfg=Config2::read(x);let s=read_state(x);let cap:usize=num(x);
    let mut tree=Search2::new(g,s,net,cfg);tree.branch2();
    let f=tree.commit();let r=&tree.nodes[0];let a=&r.acts[r.win];
    let start=Instant::now();
    let (d,law)=law7(g,f,cap).unwrap_or_default();
    let mut by=HashMap::default();
    for e in &a.kids{
        let state=tree.states[e.law.id].s;
        let n=if e.link==NIL{None}else{Some(&tree.nodes[e.link])};
        let first=scaled_t(e.init);
        let last=n.map_or(first,|v|scaled_t(v.price()));
        by.insert(state,(first,last,e.link!=NIL,e.source==e.law.id));
    }
    let cost=start.elapsed().as_nanos();
    println!("Q7 {} {} {} {} {} {} {} {cost}",f.path,f.len,f.spent,r.win,d,law.len(),scaled_t(a.v));
    for (z,w)in law{
        let (a,b,c,e)=by.get(&z).copied().unwrap_or((-1,-1,false,false));
        let (k,h)=proof5::situation(&z);
        println!("W7 {w} {a} {b} {} {} {k} {h} {}",c as u8,e as u8,write_state(z))
    }
}
