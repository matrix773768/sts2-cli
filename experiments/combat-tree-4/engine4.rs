// Installed values are in milli-HP. Serialized prices are nano-HP.
// No external ticket is passed to Search2, the menu or any price function.
fn doses4(path:u128,len:u8)->usize{
    path.to_le_bytes()[..len as usize].iter().filter(|&&a|matches!(a,82|84..=87|92|94..=97)).count()
}
struct Control4{kind:u8,den:u64,rows:Vec<(State,u64,i64)>}
fn cv4(q:&Search2,f:Front)->Option<Control4>{
    let r=&q.nodes[0];let a=&r.acts[r.win];
    let g=q.data.p.game;let m=f.m;
    if !a.open()||a.f.len!=f.len||a.f.m!=m||a.kids.len()<2||a.kids.len()>256||
        m.state.won()||m.draw==0||m.state.x[FORK]!=0||generation_mass(&m).is_some(){return None}
    let view=generation_view(g,&m.state).ok()?;
    let g=view.as_ref().unwrap_or(g);
    if strike_path(g,m,|_|0).is_some(){return None}
    // For accelerated draws count every physical rank. Check the integer
    // multiplicity including duplicates against the independent enumerator.
    let mut mass=HashMap::<State,u64>::default();
    let (d,law)=branches(g,m,false);
    for (s,w)in law{if w>0{*mass.entry(s).or_default()+=w}}
    let kind=if let Some(t)=DealTickets::new(g,m){
        if t.total()>4096{return None}
        let mut ranks=HashMap::<State,u64>::default();
        for j in 0..t.total(){*ranks.entry(t.resolve(g,j).0).or_default()+=1}
        if ranks.len()!=mass.len()||mass.iter().any(|(s,&w)|u128::from(w)*u128::from(t.total())!=u128::from(*ranks.get(s).unwrap_or(&0))*u128::from(d)){return None}
        1
    }else{2};
    if mass.len()!=a.kids.len()||mass.values().sum::<u64>()!=d{return None}
    let mut rows=vec![];
    for c in &a.kids{
        let s=q.states[c.law.id].s;
        let w=mass.remove(&s)?;
        if (w as f64/d as f64-c.law.p).abs()>1e-10{return None}
        rows.push((s,w,scaled_t(c.law.t.via+q.value(c))))
    }
    if !mass.is_empty(){return None}
    Some(Control4{kind,den:d,rows})
}
fn plain4(g:&Game,initial:State,net:&Net,mut s:State,mut ar:Stream)->i64{
    let mut p=setup(g,initial,net,true);
    let mut total=0;
    for _ in 0..96{
        if s.won(){return total}
        if telegraph(g,&s).0>170{return -1}
        let Some(a)=p.default(s)else{return -1};
        total+=i64::from(a.spent);
        print!(" {} {} {} {}",a.path,a.len,a.spent,code10(a.m.state));
        s=draw(g,a.m,&mut p.p.w,&mut ar)
    }
    if s.won(){total}else{-1}
}
fn root4(q:&Search2,step:usize,alts:&[usize]){
    let r=&q.nodes[0];let s=q.states[0].s;let f=q.commit();
    println!("H {step} {} {} {} {} {} {} {} {} {} {} {} {} {}",r.win,r.acts.len(),q.menus[0].len(),
        f.path,f.len,f.spent,code10(f.m.state),f.m.state.won()as u8,f.m.draw,f.m.turn as u8,s.x[CHOICE],forced_only(&s)as u8,write_state(s));
    let cross:Vec<_>=alts.iter().map(|&k|q.fixed5(k)).collect();
    for (i,a)in r.acts.iter().enumerate(){
        let mut m=Mass2::default();q.trace(0,i,1.,0,&mut m);
        let end=m.end.iter().sum::<f64>();let gap=m.gap.iter().sum::<f64>();
        let tail=m.tail.iter().chain(&m.fixed).sum::<f64>();
        assert!((end+gap+tail-1.).abs()<1e-8);
        if r.free(){assert!(((m.paid+m.price)*1000.-a.v).abs()<1e-4)}
        let h=a.f;
        let c=if s.x[CHOICE]==REDRAW{boundary(q.data.p.game,s,h)}else{h};
        print!("A {i} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {}",h.path,h.len,h.spent,code10(h.m.state),
            h.m.state.won()as u8,h.m.draw,h.m.turn as u8,scaled_t(a.b),scaled_t(a.v),a.stamp,pico(end),pico(gap),pico(tail),
            pico(m.reach[1]),pico(m.reach[2]),pico(m.reach[3]),pico(m.paid),pico(m.price),c.path,c.len,a.kids.len(),h.m.state.x[CHOICE]);
        for (j,&k)in alts.iter().enumerate(){
            let d=if r.free(){price5(q.data.p.game,h,k)}else{a.b};
            print!(" {} {}",scaled_t(d),scaled_t(cross[j][i]))
        }
        println!()
    }
}
fn execute4(g:&Game,initial:State,net:&Net,x:&mut Tokens){
    let cfg=Config2::read(x);
    let key:u64=num(x);let flags:u32=num(x);
    let mut s=if flags&2!=0{read_state(x)}else{initial};
    let mut w=Work::default();let mut ar=stream(0,key,0);
    let mut cost=0u64;let mut drinks=0usize;
    let n:usize=num(x);let alts:Vec<usize>=(0..n).map(|_|num(x)).collect();
    if flags&4!=0{
        let path:u128=num(x);let len:u8=num(x);
        let(m,c)=advance(g,s,&path.to_le_bytes()[..len as usize],true);
        cost+=c;drinks+=doses4(path,len);
        s=draw(g,m,&mut w,&mut ar);
        println!("X {path} {len} {c} {} {}",code10(m.state),code10(s))
    }
    for step in 0..96{
        if s.won()||telegraph(g,&s).0>170{break}
        let start=Instant::now();
        let mut q=Search2::new(g,s,net,cfg);
        q.branch2();
        let r=&q.nodes[0];let f=q.commit();let ns=start.elapsed().as_nanos();
        let z=&q.z;
        if flags&1!=0{
            root4(&q,step,&alts);
            if flags&8!=0{break}
        }
        let mut plan=None;let mut timed=0;
        if flags&16!=0{
            let before=Instant::now();
            plan=cv4(&q,f);
            if let Some(t)=&plan{
                print!("P {} {}",t.kind,t.den);
                for &(h,w,v)in &t.rows{print!(" {} {w} {v}",code10(h))}
                println!()
            }else{println!("P 0 0")}
            timed=before.elapsed().as_nanos()
        }
        let prev=code10(s);
        cost+=u64::from(f.spent);drinks+=doses4(f.path,f.len);
        s=draw(g,f.m,&mut w,&mut ar);
        let id=match &plan{Some(p)=>p.rows.iter().position(|h|h.0==s).expect("unmapped reveal")as i32,None=>-1};
        let mut label=-2;let mut dur=0;
        if flags&16!=0{
            let start=Instant::now();
            print!("L");
            label=plain4(g,initial,net,s,Stream(ar.0,ar.1,ar.2));
            println!();dur=start.elapsed().as_nanos();
        }
        println!("T {step} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {prev}",
         f.path,f.len,f.spent,r.win,r.acts.len(),scaled_t(r.price()),z.fuel,z.done,z.miss,z.leaves,q.data.stats.net_calls,q.data.stats.net_ns,
         z.gen,z.menus,z.commits,ns,code10(s),id,label,timed,dur,code10(f.m.state),q.nodes.len(),z.abort);
    }
    println!("B {cost} {} {} {drinks}",s.won()as u8,code10(s))
}
