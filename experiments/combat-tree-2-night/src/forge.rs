// Only the certified singletons occupy the bit mask. Split prints
// (including every duplicated type) keep their own pile counters.
const LOCKED_PRINTS:[(u8,u8,u8);5]=[(2,8,10),(4,32,42),(23,4,7),(28,0,0),(47,14,20)];
pub(crate) fn mask_forge(g:&Game,s:&mut State){
    if g.enemy!=122 || s.x[381]!=128{return}
    for j in 0..g.n{
        let c=g.cards[j];
        if count(s.h,j)==0{continue}
        if let Some(k)=LOCKED_PRINTS.iter().position(|v|v.0==c.kind){
            assert_eq!((c.up,count(s.h,j),c.hit),(0,1,LOCKED_PRINTS[k].1));
            s.x[381]|=1<<k;
        }
    }
}
pub(crate) fn mask_view(g:&Game,s:&State)->Option<Game>{
    if g.enemy!=122 || s.x[381]&128==0{return None}
    assert!(!g.razor && s.x[381]<160);
    let mut v=g.clone();
    for c in &mut v.cards[..v.n]{
        if let Some(k)=LOCKED_PRINTS.iter().position(|v|v.0==c.kind){
            if s.x[381]&(1<<k)!=0{
                c.up=1;c.hit=LOCKED_PRINTS[k].2;
            }
        }
    }
    Some(v)
}
#[test]
fn singleton_sweep_preserves_identity(){
    let mut g=Game::default();g.enemy=122;g.n=7;
    for (j,&(kind,hit,_))in LOCKED_PRINTS.iter().enumerate(){
        g.cards[j].kind=kind;g.cards[j].hit=hit
    }
    g.cards[5].kind=26;g.cards[6].kind=26;g.cards[6].up=1;
    for mask in 0..32u8{
        let mut s=State::default();s.x[381]=128;s.h=2*one(5);
        for j in 0..5{
            if mask&(1<<j)!=0{add(&mut s.h,j)}else{add(&mut s.b,j)}
        }
        super::forge(&g,&mut s,0,true);
        mask_forge(&g,&mut s);
        assert_eq!(s.x[381],mask+128);
        let u=generation_view(&g,&s).unwrap().unwrap();
        assert_eq!((count(s.h,5),count(s.h,6)),(0,2));
        for j in 0..5{
            let c=&u.cards[j];let h=count(s.h,j);
            assert_eq!(c.up,h);
            assert_eq!(c.hit,if h==1{LOCKED_PRINTS[j].2}else{LOCKED_PRINTS[j].1});
        }
        assert_eq!(mask_view(&u,&s).unwrap().cards,u.cards);
        s.x[381]=0;
        assert!(mask_view(&g,&s).is_none())
    }
}
// The same index can never encode a split print.
#[test]
#[should_panic]
fn reject_duplicated_singleton(){
    let mut g=Game::default();g.enemy=122;g.n=1;
    g.cards[0].kind=2;g.cards[0].hit=8;
    let mut s=State::default();s.x[381]=128;s.h=2;mask_forge(&g,&mut s)
}
