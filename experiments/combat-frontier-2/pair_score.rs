// Bind the public decision a primitive at a time. Recompute actual payments
// and chance children. There is no forecast value in this scorer.
fn consume(i:u8,a:u8,s:Hand,k:Choice,mut pass:impl FnMut(Hand,f64))->Option<Fight>{
    let code=k.y.end_word(s);
    assert_ne!(code,0);
    let mut t=s;
    for pos in (0..=(31-code.leading_zeros())/4).rev(){
        let action=((code>>(4*pos))%16) as usize;
        if action==6{
            assert_eq!(pos,0);
            let h=enemy(i,t.g.z).hit;
            let paid=pays(t.g.hp,h,t.d,false);
            assert_eq!(k.paid as f64,paid);
            t.g.z+=1;
            t.g.v=std::array::from_fn(|j|if t.g.hp[j]>0{t.g.v[j].saturating_sub(1)}else{0});
            assert_eq!(t.g,k.y.next(s));
            return Some(t.g)
        }
        let j=match action{1|2=>0,3|4=>2,5=>1,7|8=>4,9|10=>5,11|12=>6,13=>7,14=>8,15=>9,_=>unreachable!()};
        let (cost,dmg,block,_)=primitive(j);
        t.h[j]-=1;t.e-=cost;t.d+=block;
        if dmg>0{
            let tag=(action+1)%2;
            assert_ne!(t.g.hp[tag],0);
            let mut x=dmg+2*(t.g.f/3);
            if t.g.v[tag]>0{x=x*3/2}
            if j==2{t.g.v[tag]+=2}
            t.g.hp[tag]=t.g.hp[tag].saturating_sub(x.saturating_sub(t.q[tag]));
            t.q[tag]=t.q[tag].saturating_sub(x);
            if t.g.hp==[0,0]{
                assert_eq!(pos,0);assert_eq!(k.paid,0);
                return None
            }
        }
        if j==8{t.g.f+=3}
        if j==9{t.g.f+=1}
        if j==6||j==7{
            assert_eq!(pos,0);assert_eq!(k.paid,0);
            if t.g.b==EMPTY{t.g.b=rest(a,t.g.f,t.h);t.g.b[j]-=1}
            let n=len(t.g.b);assert!(n>0);
            for l in 0..10{
                if t.g.b[l]==0{continue}
                let mut u=t;u.h[l]+=1;u.g.b[l]-=1;
                pass(u,t.g.b[l]as f64/n as f64)
            }
            return None
        }
    }
    panic!("incomplete boundary")
}
fn pair_text(s:Hand)->String{
    format!("{},{},{},{},{},{},{},{},{},{},{},{}",s.g.z,s.g.hp[0],s.g.hp[1],s.g.v[0],s.g.v[1],s.g.f,s.q[0],s.q[1],show(s.h),show(s.g.b),s.e,s.d)
}
fn pilot_duo(actor:&mut PairActor,hp:[u8;2],depth:u8,trace:u8){
    let i=actor.i;let a=actor.rules.a;
    let now=Instant::now();let c=cpu();
    let root=Fight{hp,b:op3::deck_(a),..Fight::default()};
    let mut wave=BTreeMap::from([(root,1.)]);
    let mut rule=Rules::new(a);
    let mut fate=[0.;3];
    let mut score=0.;let mut segments=0.;let mut turns=0.;let mut count=0u64;let mut completed=0.;
    let mut open=0.;let mut paid1=0.;let mut firsts=[0.;2];
    for z in 0..depth{
        if wave.is_empty(){break}
        let mut keys=BTreeMap::<Hand,f64>::new();
        for (g,p)in std::mem::take(&mut wave){
            assert_eq!(g.z,z);
            turns+=p;
            for &(h,b,w)in rule.deal(g.f,g.b).iter(){*keys.entry(g.open(i,h,b)).or_default()+=p*w}
        }
        for en in (0..=3).rev(){
            let mut extra=BTreeMap::<Hand,f64>::new();
            for (s,p)in keys{
                if s.e<en{*extra.entry(s).or_default()+=p;continue}
                assert_eq!(s.e,en);
                count+=1;segments+=p;
                let choice=actor.pick(s);
                let x=choice.y;
                let left=x.left(s.g.hp);
                let cost=choice.paid as f64;
                score+=p*cost;
                if z==0{
                    paid1+=p*cost;
                    if s.e==3{open+=p*choice.quote}
                    for j in 0..2{firsts[j]+=p*(s.g.hp[j]-left[j])as f64}
                }
                let k=consume(i,a,s,choice,|y,w|*extra.entry(y).or_default()+=p*w);
                if let Some(g)=k{*wave.entry(g).or_default()+=p}
                if left==[0,0]{completed+=p}
                if s.g.hp[0]>0&&s.g.hp[1]>0{
                    if left[0]==0&&left[1]==0{fate[2]+=p}
                    else if left[0]==0{fate[0]+=p}
                    else if left[1]==0{fate[1]+=p}
                }
                if trace>=2||trace==1&&z==0&&s.e==3{
                    println!("PAIR,{},{},{},{},{:.16e},{},{},{:.12}",actor.arm,hp[0],hp[1],pair_text(s),p,x.end_word(s),choice.paid,choice.quote);
                }
            }
            keys=extra;
        }
        assert!(keys.is_empty());
    }
    let rest=wave.values().sum::<f64>();
    assert!((rest+completed-1.).abs()<1e-8);
    println!("SCORE,{},{},{},{score:.14},{rest:.13e},{count},{segments:.9},{turns:.9},{open:.12},{paid1:.9},{:.9},{:.9},{:.9},{:.9},{:.9},{},{},{},{},{},{},{},{},{},{}",actor.arm,
        hp[0],hp[1],firsts[0],firsts[1],fate[0],fate[1],fate[2],
        actor.menus.raw,actor.menus.kept,actor.far.index.len(),actor.far.count,actor.decisions.len(),
        actor.memo.len(),actor.calls,actor.quotes,now.elapsed().as_nanos(),cpu()-c)
}
fn pair_state(x:&[u8])->Hand{
    assert_eq!(x.len(),30);
    Hand{g:Fight{z:x[0],hp:[x[1],x[2]],v:[x[3],x[4]],f:x[5],b:x[18..28].try_into().unwrap()},
        q:[x[6],x[7]],h:x[8..18].try_into().unwrap(),e:x[28],d:x[29]}
}
fn pair_bench(i:u8,a:u8,hp:[u8;2],end:u8,methods:&[&str],n:u8){
    for j in 0..n{
        let mut modes=methods.to_owned();
        if j%2!=0{modes.reverse()}
        let seed=98210+j as u64/2;
        for m in modes{
            let c=cpu();let t=Instant::now();
            let mut actor=PairActor::new(i,a,end,m);
            let mut g=Fight{hp,b:op3::deck_(a),..Fight::default()};
            let mut law=Rules::new(a);
            let mut play=0;let mut first=0;let mut paid=0;let mut segments=0;let mut code=0;
            'life:loop{
                assert!(g.z<36);
                let mut u=uniform(seed,g.z+1,0);
                let &(h,b,_)=law.deal(g.f,g.b).iter().find(|r|{u-=r.2;u<0.}).unwrap();
                let mut s=g.open(i,h,b);
                let mut count=0;
                loop{
                    let k=Instant::now();
                    let act=actor.pick(s);
                    let dt=k.elapsed().as_nanos();play+=dt;
                    if segments==0{first=dt;code=act.y.end_word(s)}
                    paid+=act.paid as u32;segments+=1;
                    count+=1;
                    let mut u=uniform(seed,g.z+1,count);
                    let mut draw=None;
                    if let Some(y)=consume(i,a,s,act,|z,p|{u-=p;if u<0.&&draw.is_none(){draw=Some(z)}}){g=y;break}
                    else if let Some(y)=draw{s=y}else{break 'life}
                }
            }
            let (memo,work)=(actor.memo.len(),actor.far.count);
            drop(actor);drop(law);
            let ns=t.elapsed().as_nanos();
            println!("PERF,{m},{},{},{j},{first},{play},{ns},{},{code},{paid},{},{segments},{memo},{work}",hp[0],hp[1],cpu()-c,g.z+1)
        }
    }
}
fn main(){
    let args=std::env::args().skip(1).collect::<Vec<_>>();
    let i=args[1].parse().unwrap();let a=args[2].parse().unwrap();
    let hps:Vec<[u8;2]>=args[3].split(',').map(|v|{
        let (x,y)=v.split_once('.').unwrap();[x.parse().unwrap(),y.parse().unwrap()]
    }).collect();
    let d=args[4].parse().unwrap();let end=args[5].parse().unwrap();let level=args[6].parse().unwrap();
    let methods=args[7].split(',').collect::<Vec<_>>();
    match args[0].as_str(){
        "flow"=>for m in methods{
            let mut actor=PairActor::new(i,a,end,m);
            for &hp in &hps{pilot_duo(&mut actor,hp,d,level)}
        },
        "bench"=>for hp in hps{pair_bench(i,a,hp,end,&methods,level)},
        "ask"=>{
            let mut actors=methods.into_iter().map(|m|PairActor::new(i,a,end,m)).collect::<Vec<_>>();
            for line in io::stdin().lock().lines(){
                let s=pair_state(&line.unwrap().split_whitespace().map(|x|x.parse().unwrap()).collect::<Vec<u8>>());
                for a in &mut actors{
                    let b=a.pick(s);
                    print!("{} {} {:.12} ",b.y.end_word(s),b.paid,b.quote)
                }
                println!();io::stdout().flush().unwrap()
            }
        },
        _=>unreachable!()
    }
}
