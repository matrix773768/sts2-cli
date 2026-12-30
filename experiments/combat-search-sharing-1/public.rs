// These features are calculated only for paid, publicly projected successors.
// They are not an identity test. They cannot supply rule bounds or an action.
pub fn pub_ss(p:&Position)->V{
    let b=board(&p.s);
    let dex=por9::power(&b.powers,"Dexterity");
    let mut attack=0;let mut block=0;let mut reveals=0;let mut power=0;let mut zero=0;
    let mut cards=vec![];
    for x in &b.hand{
        cards.push((&x.kind,x.level,x.cost));
        if x.cost>b.energy||x.cost<0{continue}
        let dmg=por9::hit(x,&b,None);
        if x.card_type=="Attack"{attack+=dmg}
        if x.block>0{block+=(x.block+dex).max(0)}
        reveals+=i32::from(por9::reveal(&x.kind));
        power+=i32::from(por9::booster(&x.kind));
        zero+=i32::from(x.cost==0);
    }
    cards.sort();
    json!({"x":[hp(p)as i32,b.energy,b.block,por9::incoming(&b),por9::hp(&b),por9::alive(&b)as i32,
           attack,block,reveals,power,zero,por9::power(&b.powers,"Strength"),dex,b.hand.len()as i32,
           b.discard.len()as i32,b.top.len()as i32,p.s.player.draw.len()as i32],
           "h":cards})
}
pub fn label_ss(p:&Position,seq:&[usize])->String{
    let a=menu(&p.s)[seq[0]].run;
    let b=board(&p.s);
    let (source,target)=entry(&b,a);
    format!("{source}/{target}")
}
// Establish small support by partitioning uncovered intervals. If it does not
// close, discard the pilot partition and use a common stratified integration
// grid. Do not conflate its quadrature weights with located physical mass.
pub fn cells_ss(f:&Fragment,n:usize,w:&mut Work)->(bool,Vec<(f64,f64,f64,f64,Position)>){
    let mut gaps=vec![(0.,1.)];let mut rows=Vec::new();
    let mut seen=0.;
    while !gaps.is_empty()&&rows.len()<n{
        let (l,h)=gaps.pop().unwrap();
        let r=l+(h-l)*0.52731;
        let y=edge(w,&f.before,&f.op,Some(r),0.).expect("partition");
        let a=y.law.lo.max(l).min(h);let b=(y.law.lo+y.law.p).min(h).max(a);
        assert!(a<=r+1e-10 && b>=r-1e-10);
        if b-a<=0.{break}
        if a-l>1e-13{gaps.push((l,a))}
        if h-b>1e-13{gaps.push((b,h))}
        rows.push((a,b,b-a,r,y.pos));seen+=b-a;
    }
    if gaps.is_empty()&&f64::abs(seen-1.)<1e-10{
        rows.sort_by(|x,y|x.0.total_cmp(&y.0));
        return (true,rows)
    }
    if std::env::var("SS1_SMALL").is_ok(){return (false,Vec::new())}
    rows.clear();
    for k in 0..n{
        let r=(k as f64+rank(0xd4c067c126b^k as u64))/(n as f64);
        let y=edge(w,&f.before,&f.op,Some(r),0.).expect("strata");
        let a=y.law.lo;let b=a+y.law.p;
        assert!(a<=r+1e-10 && b>=r-1e-10);
        if let Some(t)=rows.last_mut(){
            if t.0==a&&t.1==b&&b>a{
                assert!(t.4.s==y.pos.s&&t.4.spent==y.pos.spent);
                t.2+=1./(n as f64);continue
            }
        }
        rows.push((a,b,1./(n as f64),r,y.pos));
    }
    (false,rows)
}
