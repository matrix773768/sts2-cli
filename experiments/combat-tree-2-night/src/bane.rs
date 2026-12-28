// The one unplayable ethereal card cannot be played, recovered, upgraded
// or selected in this domain. It is tracked as one of three public
// locations, retaining the top order, actual hand limit and draw tickets.
pub(crate) const CURSE:usize=381;
pub(crate) fn onboard(s:&State,n:u8)->bool{s.x[ROOM]==SOUL && s.x[CURSE]==n}
pub(crate) fn lacking(s:&State)->u8{10-size(s.h)-u8::from(onboard(s,2))}
pub(crate) fn include_curse(g:&Game,m:Move,s:State,n:u8,audit:bool)->(u64,Mass){
    assert_eq!((s.x[ABACUS],m.intents),(0,0));
    let mut den=0;
    let mut rows=Vec::new();
    for take in 0..=1{
        if n==0 && take==1 || take==0 && size(s.b)<n{continue}
        let deal=if audit{physical(s.b,s.r,n-take)}else{grouped(s.b,s.r,n-take)};
        den+=deal.den;
        for row in deal.rows{
            let mut z=finish(s,row,m.after);
            if take!=0{z.x[CURSE]=2;on_draw(&mut z,1)}
            wake_redirect(g,&mut z);
            rows.push((z,row.3));
        }
    }
    assert_eq!(den,rows.iter().map(|v|v.1).sum::<u64>());
    (den,rows)
}
#[test]
fn simultaneous_extra_type(){
    let mut g=Game::default();g.enemy=SOUL;g.n=2;
    g.cards[0].hit=6;g.cards[1].hit=0;
    let mut s=State::default();s.x[0]=100;s.x[ROOM]=SOUL;s.x[CURSE]=1;
    s.b=2+one(1);
    let mut m=Move::new(s);m.draw=2;
    for audit in [false,true]{
        let (d,v)=branches(&g,m,audit);
        assert_eq!(d,6);
        assert_eq!(v.iter().filter(|(t,_)|onboard(t,2)).map(|x|x.1).sum::<u64>(),3);
        assert!(v.iter().all(|(t,_)|lacking(t)==8));
        let (d,v)=prefix_run(&g,s,1,audit);
        assert_eq!(v.iter().filter(|(t,_)|onboard(t,2)).map(|x|x.1).sum::<u64>()*2,d);
        m.state.b=0;m.state.r=3;
        let (q,t)=branches(&g,m,audit);
        assert_eq!(q,3);assert_eq!(t.len(),1);assert_eq!(t[0].0.h,1);
        assert!(onboard(&t[0].0,2));m.state=s;
    }
}
