// 16 live types plus a separate Bane. Only a previously exhausted
// Offering+ can give up its type slot. No card recovery in this profile.
fn full_beast(s:&State)->bool{s.x[ROOM]==201 && s.x[CURSE]!=0 && restricted(s)}
fn gift_slot(g:&Game,s:&State,c:Card)->Result<usize,Fault>{
    let k=slot(g,c);
    if k.is_ok() || !full_beast(s) {return k}
    if g.n!=16 || g.cards[15].kind!=OFFER || s.x[LIVE]!=0 && s.x[CHOICE]!=OFFER_CHOICE{
        return Err(Fault::Limit)
    }
    if count(s.h|s.r|s.b,15)>0 || s.x[CHOICE]!=0 && s.x[CHOICE]!=OFFER_CHOICE {
        return Err(Fault::Limit)
    }
    if !persistent(c.kind) || lacking(s)==0{return Err(Fault::Limit)}
    Ok(15)
}
#[test]
fn use_retired_slot(){
    let mut g=Game{n:16,enemy:201,..Game::default()};
    g.cards[15]=Card{kind:OFFER,up:1,energy:0,hit:0,block:0,target:0};
    g.cards[13]=result_at(73).unwrap();
    let mut s=State::default();s.x[ROOM]=201;s.x[CURSE]=1;s.x[0]=150;s.x[LENGTH]=245;
    for n in 0..4{
        s.b=if n==0{one(15)}else{0};
        s.r=if n==1{one(15)}else{0};
        s.h=if n==2{one(15)}else{0};
        assert_eq!(gift_slot(&g,&s,result_at(73).unwrap()),Ok(13));
        assert_eq!(gift_slot(&g,&s,result_at(70).unwrap()).is_ok(),n==3);
        let mut m=Move::new(s);
        m.state.x[FORK]=POWER_FORK;
        let (d,rows)=resolve_market(&g,m).unwrap();
        assert_eq!(d,4896);
        let mut census=std::collections::HashMap::new();
        for i in 0..d{
            let z=reveal_generation(&g,m,i).unwrap();
            let y=choose_offer(&g,z,pickup(&g,z).unwrap()).unwrap().state;
            *census.entry(y).or_insert(0u64)+=1;
            if y.x[LIVE]!=0 && y.x[LIVE]!=73{
                assert_eq!(n,3);
                let t=generation_view(&g,&y).unwrap().unwrap();
                assert_eq!(t.n,16);
                assert_eq!(t.cards[15],result_at(y.x[LIVE]).unwrap());
                assert_eq!(y.x[CHEAP],16);
            }
        }
        assert_eq!(census,rows.into_iter().collect());
    }
    s.x[CURSE]=2;s.h=9;
    assert!(gift_slot(&g,&s,result_at(70).unwrap()).is_err());
}
