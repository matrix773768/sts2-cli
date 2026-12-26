fn main(){
    let mut z=Engine::default();
    for line in io::stdin().lock().lines(){
        let input=line.unwrap();
        if input=="clear"{z=Engine::default();println!("ok");io::stdout().flush().unwrap();continue}
        let x:Vec<u8>=input.split_whitespace().map(|v|v.parse().unwrap()).collect();
        let (cmd,mode,n,offset,level,a,t,hp)=(x[0],x[1],x[2]as usize,x[3]as u64,x[4],x[5],x[6],x[7]);
        let g=G{i:x[8],h:[x[9],x[10]],v:[x[11],x[12]],m:x[13],s:x[14],w:x[15],q:[x[16],x[17]],f:x[18]};
        let h:B=x[19..29].try_into().unwrap();let b:B=x[29..39].try_into().unwrap();
        let (e,d)=(x[39],x[40]);
        assert!(x.len()==41&&matches!(a,4|12)&&matches!(g.i,0|7)&&g.f==0&&g.s<=40&&t<=16);
        if cmd!=2 && cmd!=4 && cmd!=6{z=Engine::default()}
        let start=Instant::now();
        if z.deck==0{
            z=Engine{deck:a,prog:Program::lower(deck(a)),mode,n,offset,level,profile:cmd==3,
                dist:vec![None;480],..Engine::default()};
        }
        assert_eq!((a,mode,n,offset,level),(z.deck,z.mode,z.n,z.offset,z.level));
        if cmd==5||cmd==4{
            let r=z.before(t,g,b);println!("{r}");io::stdout().flush().unwrap();continue
        }
        z.top.clear();z.cnt=Counters::default();
        let (val,x)=z.pick(t,g,h,b,e,d,true,false,true,hp);
        let ns=start.elapsed().as_nanos();
        let states=z.val.len();let menus=z.menus.len();let c=z.cnt;
        let tick=Instant::now();
        let y=if cmd==1||cmd==3||cmd==6{
            if val>=INF{Truth{open:1.,..Truth::default()}}else{z.execute(t,x,h,b,e,d)}
        }else{Truth::default()};
        let check=tick.elapsed().as_nanos();
        print!("{} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {}",
           val,x.p,ns,states,menus,c.picks,c.edges,c.hits,c.menu_hits,c.deals,c.offered,c.kept,c.solo,c.contested,
           c.eligible,c.tests,c.bound_hits,c.cuts,c.affected,c.rule_ns,c.wide,c.root_calls,
           y.cost,y.open,y.steps,check,z.real.len(),z.cnt.root_calls-c.root_calls,z.val.len()-states,
           z.cnt.edges-c.edges,z.cnt.hits-c.hits,z.cnt.cuts-c.cuts);
        print!(" {}",c.eligible_ns);
        for (k,v) in &z.top{print!(" |{k} {v}")}
        for row in &z.audit{print!(" #");for x in row{print!(" {x}")}}
        println!();io::stdout().flush().unwrap()
    }
}
