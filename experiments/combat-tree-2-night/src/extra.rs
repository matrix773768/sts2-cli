// Bane is independently tracked. A reserved selection in the hand becomes
// a discard before (and only for accounting until) the next actual draw.
// Headbutt's index 17 names the extra visible singleton, never a pile slot.
pub(crate) fn top_curse(z:&mut State){
    assert!(onboard(z,4));
    z.x[CURSE]=1;
    push_top(z,16)
}
pub(crate) fn recycled_curse(g:&Game,m:Move,mut s:State,n:u8,physical_slots:bool)->(u64,Mass){
    assert!(s.x[ROOM]==VANTOM && onboard(&s,4));
    assert_eq!((s.x[ABACUS],m.intents,s.x[TOP]),(0,0,0));
    let k=size(s.b);
    assert!(k<n);
    s.h+=s.b;
    on_draw(&mut s,k);
    s.b=core::mem::take(&mut s.r);
    s.x[CURSE]=1;
    include_curse(g,m,s,n-k,physical_slots)
}
#[test]
fn more_than_sixteen_prints(){
    let mut g=Game{enemy:VANTOM,n:2,..Game::default()};
    g.cards[0]=Card{kind:19,up:0,energy:1,hit:9,block:0,target:1};
    g.cards[1]=Card{kind:1,up:0,energy:1,hit:0,block:5,target:0};
    let mut s=State::default();
    s.x[0]=183;s.x[ROOM]=VANTOM;s.x[POT]=44;s.x[E]=3;s.x[CURSE]=2;s.h=1;
    let t=play(&g,s,82).state;
    assert_eq!(t.x[CHOICE],REDRAW);
    let mut a=[0;96];let mut b=[0;96];
    let i=legal(&g,t,&mut a);let j=auditor_menu(&g,t,&mut b);
    a[..i].sort();b[..j].sort();
    assert_eq!(&a[..i],&[65,81,121]);assert_eq!(a[..i],b[..j]);
    for order in [[65,121],[121,65]]{
        let x=play(&g,t,order[0]);assert_eq!(x.draw,0);
        assert_eq!(x.state.x[CHOICE],REDRAW);
        let m=play(&g,x.state,order[1]);
        assert_eq!(m.draw,2);assert_eq!(m.state.x[CURSE],4);
        let (_,v)=branches(&g,m,false);assert_eq!(v.len(),1);
        let p=v[0].0;assert_eq!((p.h,p.b,p.r,p.x[CURSE]),(1,0,0,2));
    }
    s.x[CURSE]=4;
    let h=play(&g,s,1).state;
    assert_eq!((h.x[TOP],h.x[CURSE],h.x[CHOICE]),(17,1,0));
    s.r=one(1);
    let h=play(&g,s,1).state;
    assert_eq!(h.x[CHOICE],9);
    let q=play(&g,h,121).state;
    assert_eq!((q.x[TOP],q.x[CURSE],q.r,q.x[CHOICE]),(17,1,257,0));
    let mut m=Move::new(q);m.draw=1;
    let (d,p)=branches(&g,m,false);
    assert_eq!(d,1);assert_eq!((p[0].0.x[CURSE],p[0].0.x[TOP]),(2,0));
    // One compulsory draw, plus two from three ordinary cards and Bane.
    s.h=0;s.b=1;s.r=3*one(1);
    for physical in [false,true]{
        let mut m=Move::new(s);m.draw=3;
        let (d,p)=branches(&g,m,physical);
        assert_eq!(d,6);
        assert_eq!(p.iter().filter(|(x,_)|x.x[CURSE]==2).map(|x|x.1).sum::<u64>(),3);
        assert!(p.iter().all(|(x,_)|x.r==0&&lacking(x)==7));
    }
}
