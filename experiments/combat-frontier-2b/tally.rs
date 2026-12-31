// This pass alone carries historical payments. The policy receives only Hand.
const DEAD:usize=64;
type Cash=[f64;DEAD+1];
fn send(to:&mut Cash,from:&Cash,p:f64,cost:usize){
    for (k,x) in from.iter().enumerate(){
        if *x>0.{to[(k+cost).min(DEAD)]+=p*x}
    }
}
fn tally(actor:&mut PairActor,hp:[u8;2],depth:u8){
    let i=actor.i;let a=actor.rules.a;
    let initial=Fight{hp,b:op3::deck_(a),..Fight::default()};
    let mut start=[0.;DEAD+1];start[0]=1.;
    let mut wave=BTreeMap::from([(initial,start)]);let mut rule=Rules::new(a);
    let mut ending=[0.;DEAD+1];let mut seen=0;let mut score=0.;let mut xp=0.;let mut turns=0.;
    for z in 0..depth{
        if wave.is_empty(){break}
        let mut open=BTreeMap::<Hand,Cash>::new();
        for (g,hist)in std::mem::take(&mut wave){
            assert_eq!(z,g.z);
            turns+=hist.iter().sum::<f64>();
            for &(h,b,w)in rule.deal(g.f,g.b).iter(){
                send(open.entry(g.open(i,h,b)).or_insert([0.;DEAD+1]),&hist,w,0)
            }
        }
        for e in (0..=3).rev(){
            let mut extra=BTreeMap::<Hand,Cash>::new();
            for (s,hist)in open{
                if s.e<e{send(extra.entry(s).or_insert([0.;DEAD+1]),&hist,1.,0);continue}
                assert_eq!(s.e,e);
                seen+=1;
                let choice=actor.policy_for_tally(s);
                let fee=choice.paid as usize;
                let mass=hist.iter().sum::<f64>();
                score+=mass*fee as f64;
                xp+=mass;
                if let Some(g)=consume(i,a,s,choice,|u,p|{
                    assert_eq!(fee,0);
                    send(extra.entry(u).or_insert([0.;DEAD+1]),&hist,p,0)
                }){
                    send(wave.entry(g).or_insert([0.;DEAD+1]),&hist,1.,fee)
                }else if choice.y.left(s.g.hp)==[0,0]{
                    assert_eq!(fee,0);
                    send(&mut ending,&hist,1.,0)
                }
            }
            open=extra
        }
        assert!(open.is_empty())
    }
    assert!(wave.is_empty()&&(ending.iter().sum::<f64>()-1.).abs()<1.0e-8);
    print!("CASH,{},{},{},{seen},{score:.15},{xp:.12},{turns:.12}",actor.arm,hp[0],hp[1]);
    for x in ending{print!(",{x:.17e}")}println!()
}
