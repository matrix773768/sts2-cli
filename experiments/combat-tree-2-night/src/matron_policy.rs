fn actual(b:&Bound,st:Facts,h:u8,p:u8,r:&Hand)->State{
    let mut s=b.model(st,unpack(r.h));
    s.b=unpack(r.b);s.r-=s.b;s.x[120]=h;s.x[0]=p;
    s
}
fn finish(b:&Bound,s:State,mut word:u64,policy:bool)->(Move,u64){
    let mut path=vec![];
    let mut z=s;
    loop{
        assert!(word!=0);
        let a=(word as u8)-1;
        word>>=8;
        let m=play(&b.g,z,a);
        path.push(a);z=m.state;
        if z.won()||m.turn{
            assert!(word==0||!policy);
            break
        }
    }
    let (m,c)=advance(&b.g,s,&path,true);
    assert!(m.state==z);
    let mut a=0;
    for v in path.into_iter().rev(){a=(a<<8)+v as u64+1}
    assert!(m.turn||m.state.won());
    assert_eq!(c,u64::from(s.x[120]-z.x[120])+if z.x[120]==0{128}else{0});
    (m,a)
}
fn action(b:&Bound,s:State,best:Edge,mode:&str)->(Move,u64){
    if mode=="oracle"{return finish(b,s,best.path,false)}
    println!("Q {}",write_state(s));io::stdout().flush().unwrap();
    let mut reply=String::new();io::stdin().read_line(&mut reply).unwrap();
    let cmd=reply.trim().parse::<u64>().unwrap();
    finish(b,s,cmd,true)
}
fn walk(b:&Bound,p:&mut Plan,mode:&str){
    // Prefix policy evaluation. The oracle is consulted only AFTER an
    // external action. A hand with zero optimal wins cannot help any actor.
    let mut now=HashMap::<Node,u128>::new();
    now.insert(((info(b.s),START),60,233),1);
    let mut done=Score::default();
    let mut expected=p.val(0,(info(b.s),START),60,233);
    let mut history=Vec::new();
    for i in 0..p.den.len()-1{
        let mut next=HashMap::<Node,u128>::new();
        let (mut before,mut after)=(done,done);
        let mut tested=0;let mut active=0;let mut chosen=0;let mut censor=0;
        let mut win=[0u128;61];let mut largest=0;
        let mut names=now.keys().copied().collect::<Vec<_>>();names.sort_unstable();
        let mut replies=Vec::new();
        if mode!="oracle"{
            // Preannounce all queries in identical sorted order so the
            // caller can distribute them among ordinary independent actors.
            let mut count=0;
            for &((st,bg),h,hp)in &names{
                for r in &p.cache.draws[&bg].rows{
                    let (_,v)=p.choice(i,st,h,hp,r);
                    if v.w==0{continue}
                    println!("Q {}",write_state(actual(b,st,h,hp,r)));
                    count+=1;
                }
            }
            println!("ISSUE {} {count}",i+1);io::stdout().flush().unwrap();
            let mut line=String::new();
            io::stdin().read_line(&mut line).unwrap();
            if line.trim()=="stop"{return}
            replies=line.split_whitespace().map(|q|q.parse::<u64>().unwrap()).collect();
            assert_eq!(replies.len(),count);
        }
        for &((st,bg),h,hp)in &names{
            let f=now[&((st,bg),h,hp)];
            for r in &p.cache.draws[&bg].rows{
                let w=f*r.n as u128;
                tested+=1;
                let (best,v)=p.choice(i,st,h,hp,r);
                if v.w==0{continue}
                active+=1;
                let s=actual(b,st,h,hp,r);
                let (m,word)=if mode=="oracle"{action(b,s,best,mode)}else{finish(b,s,replies[active-1],true)};
                let z=m.state;
                let v2=if z.won(){
                    assert!(!m.turn&&z.x[120]==h);
                    win[h as usize]+=w*p.den[i+1];
                    done.w+=w*p.den[i+1];done.r+=w*p.den[i+1]*h as u128;
                    Score{w:p.den[i+1],r:p.den[i+1]*h as u128}
                }else if z.x[120]==0{Score::default()}else{
                    let q=info(z);
                    assert!(m.draw==5 && z.h==0 && z.b==s.b && z.r==b.deck-z.b);
                    let rem=p.val(i+1,(q,r.b),z.x[120],z.x[0]);
                    if rem.w>0{*next.entry(((q,r.b),z.x[120],z.x[0])).or_default()+=w}
                    rem
                };
                assert!(v>=v2);
                if v==v2{chosen+=1}
                if v2.w==0{censor+=1}
                if w*(v.w-v2.w)>largest{
                    largest=w*(v.w-v2.w);
                    history.push((i,largest,format!("G {} {} {} {} {} {} {} {} {} {}",i+1,w,v.w,v2.w,best.path,word,h,hp,r.n,write_state(s))));
                }
                before.w+=w*v.w;before.r+=w*v.r;
                after.w+=w*v2.w;after.r+=w*v2.r;
            }
        }
        assert_eq!(before,expected);
        let wins=win.iter().sum::<u128>();
        if mode=="oracle"{assert_eq!(before,after)}
        println!("F {} {} {tested} {active} {chosen} {censor} {} {} {} {} {} {} {} {}",i+1,names.len(),next.len(),before.w,after.w,wins,done.w,after.r,done.r,largest);
        for (h,w)in win.into_iter().enumerate(){if w>0{println!("A {} {h} {w}",i+1)}}
        if largest>0{println!("{}",history.last().unwrap().2)}
        io::stdout().flush().unwrap();
        now=next;expected=after;
        if now.is_empty(){break}
    }
    assert!(now.is_empty() && expected==done);
    println!("FINAL {} {} {}",p.den[0],done.w,done.r);
}
fn stream(b:&Bound,p:&mut Plan){
    // One already public state per request. Nothing after the next draw.
    println!("READY");io::stdout().flush().unwrap();
    for line in io::stdin().lock().lines(){
        let text=line.unwrap();let mut args=text.split_whitespace();
        let turn:usize=num(&mut args);
        let s=read_state(&mut args);assert!(args.next().is_none());
        assert!((1..p.den.len()).contains(&turn));
        let r=Hand{h:encode(s.h),b:encode(s.b),n:1};
        let st=info(s);let (h,hp)=(s.x[120],s.x[0]);
        assert!(if turn==1{s==b.s}else{s==actual(b,st,h,hp,&r)});
        let (a,v)=p.choice(turn-1,st,h,hp,&r);
        let (_,word)=finish(b,s,a.path,false);
        println!("ANSWER {word} {} {} {}",v.w,v.r,p.den[turn]);
        io::stdout().flush().unwrap()
    }
}
