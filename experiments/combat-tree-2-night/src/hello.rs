// Precondition proved at binding: a single level-zero power, no retain,
// extra-draw-on-grant, start-turn response or hand overflow. The native
// grant goes to hand BEFORE ordinary draws. Consequently it never enters
// the refill pool in this event. Compute the ordinary distribution once.
pub(crate) fn common_deal(g:&Game,m:Move,physical:bool)->(u64,Mass){
    assert!(seeded(g) && m.draw<=9 && m.state.x[HELLO]==1);
    assert!(size(m.state.h)+m.draw<10);
    let mut output=Vec::new();
    let slots=(0..12).chain(16..24);
    if physical {
        let mut d=None;
        for k in slots.rev(){
            let mut t=m;
            add(&mut t.state.h,k);
            if matches!(k,6|7|8|11){t.state.x[COPIED_STRIKES]+=1}
            let (v,rows)=old_deal(g,t,true);
            assert_eq!(*d.get_or_insert(v),v);
            output.extend(rows);
        }
        return (d.unwrap()*20,output)
    }
    let (den,base)=old_deal(g,m,false);
    assert!(base.len()<=135000);
    output.reserve(base.len()*20);
    for (s,w)in base{
        assert!(size(s.h)<10);
        for k in slots.clone(){
            let mut t=s;
            // Keep capacity for putting unspent charges back. Exceeding
            // the supported pile size is a hard rejection of the request.
            let mut total=count(s.h,k)+count(s.b,k)+count(s.r,k);
            if k<12{
                let v=31+k;
                total+=count(s.h,v)+count(s.b,v)+count(s.r,v);
                if k==2||k==6{
                    let j=new_fee(v);total+=count(s.h,j)+count(s.b,j)+count(s.r,j);
                }
            }
            assert!(total<max_h(k));
            add(&mut t.h,k);
            if matches!(k,6|7|8|11){t.x[COPIED_STRIKES]+=1}
            output.push((t,w))
        }
    }
    (den*20,output)
}
#[test]
fn hello_fields_and_fees(){
    let mut b=0;
    for j in 0..TYPES{
        let u=one(j);
        assert_eq!(b&mask_h(j),0);assert_eq!(first_h(u),j);
        assert_eq!(h_slot(h_play(j,0)),j);
        b|=mask_h(j);
        assert_eq!(count(b,j),max_h(j))
    }
    assert_eq!(b,u128::MAX);
    let mut s=State::default();s.h=one(2)+one(33)+one(12)+one(31)+one(0);
    let g=Game{n:47,..Game::default()};
    assert!(allow_cut(&s));h_discount(&g,&mut s);
    assert_eq!(s.h,one(33)+one(45)+one(43)+2*one(31));
    assert!(!allow_cut(&s));
}
#[test]
fn hello_cross(){
    let mut g=Game::default();g.enemy=127;g.n=28;
    g.cards[26].kind=WELCOME;
    for (i,j)in (0..12).chain(16..24).enumerate(){g.cards[j].kind=COMMON[i]}
    let mut s=State::default();s.x[HELLO]=1;s.x[HP]=30;
    s.b=one(0)+2*one(12)+one(25);s.r=one(22)+one(8);
    for draw in [1,3,4,5]{
        let mut m=Move::new(s);m.draw=draw;m.turn=true;
        let (d,a)=branches(&g,m,false);
        let (e,b)=branches(&g,m,true);
        assert_eq!(d,e);assert_eq!(a.len(),b.len());
        for (t,n) in &a{
            assert!(b.contains(&(*t,*n)));
            assert_eq!(size(t.h),1+draw)
        }
        assert_eq!(a.iter().map(|x|x.1).sum::<u64>(),d);
    }
}
