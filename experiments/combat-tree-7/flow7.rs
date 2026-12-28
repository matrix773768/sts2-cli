// Independent frozen-controller graph builder. Compiled against TREE-4 v1,
// not against TREE-7. No receipt, witness or future ticket enters the chooser.
// Vertex 0 is victory. A truncated vertex is an explicit unknown sink.
fn archive7(g:&Game,net:&Net,x:&mut Tokens){
    let cfg=Config2::read(x);
    let s=read_state(x);let cap:usize=num(x);let width:usize=num(x);
    assert!(cap<=400000&&width<=24000&&!s.won()&&s.x[121]==0);
    let mut index=HashMap::<State,usize>::default();
    let mut queue=vec![s];index.insert(s,1);
    let (mut i,mut edges,mut censored,mut atoms)=(0,0usize,0usize,0usize);
    let mut t=0u128;
    while i<queue.len() && i<cap && edges<cap*24 && queue.len()<cap+50000{
        let s=queue[i];i+=1;
        if telegraph(g,&s).0>170{censored+=1;println!("GF {i} {} 0 0 0 1 -1 1",code10(s));continue}
        let start=Instant::now();
        let mut q=Search2::new(g,s,net,cfg);q.branch2();
        let f=q.commit();
        t+=start.elapsed().as_nanos();drop(q);
        let (a,fee)=advance(g,s,&f.path.to_le_bytes()[..f.len as usize],true);
        assert!(a==f.m && fee==u64::from(f.spent));
        let view=generation_view(g,&a.state).unwrap();
        let game=view.as_ref().unwrap_or(g);
        let skip=generation_mass(&a).is_some_and(|d|d>width as u64)
            ||DealTickets::new(game,a).is_some_and(|d|d.total()>500000);
        let (den,v)=if skip{(0,vec![])}else{branches(game,a,false)};
        if skip||v.len()>width{
            censored+=1;
            println!("GF {i} {} {} {} {fee} 1 -1 1",code10(s),f.path,f.len);continue
        }
        assert!(den>0&&v.iter().all(|(_,w)|*w>0)&&v.iter().map(|v|v.1).sum::<u64>()==den);
        if a.draw!=0||a.state.x[FORK]!=0{
            let (d,other)=branches(game,a,true);
            assert!(d>0&&other.iter().all(|(_,w)|*w>0)&&other.iter().map(|v|v.1).sum::<u64>()==d);
            let mut mass=HashMap::<State,i128>::default();
            for (y,w)in &v{*mass.entry(*y).or_default()+=i128::from(*w)*i128::from(d)}
            for (y,w)in &other{*mass.entry(*y).or_default()-=i128::from(*w)*i128::from(den)}
            assert!(mass.values().all(|&w|w==0));atoms+=1
        }
        let mut links=Vec::<(usize,u64)>::new();
        for (y,n)in v{
            let id=if y.won(){0}else if let Some(&known)=index.get(&y){known}
                else{queue.push(y);let j=queue.len();index.insert(y,j);j};
            links.push((id,n))
        }
        links.sort_unstable_by_key(|q|q.0);
        let mut line=format!("GF {i} {} {} {} {fee} {den}",code10(s),f.path,f.len);
        let mut offset=0;
        while offset<links.len(){
            let id=links[offset].0;let mut wt=0;edges+=1;
            while offset<links.len()&&links[offset].0==id{wt+=links[offset].1;offset+=1}
            use std::fmt::Write as _;
            write!(line," {id} {wt}").unwrap();
        }
        println!("{line}")
    }
    println!("GT {i} {} {edges} {censored} {atoms} {t}",queue.len())
}
