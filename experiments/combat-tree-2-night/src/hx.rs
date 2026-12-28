#[test]
fn hello_high_insanity(){
    let mut g=Game::default();g.enemy=206;g.n=33;
    for j in 0..33{
        g.cards[j].kind=1;g.cards[j].energy=1;
    }
    let mut s=State::default();
    s.x[ROOM]=206;s.x[HP]=59;s.x[0]=200;
    s.h=one(12)+one(30);begin_touch(&g,&mut s);
    let mut a=[0;96];let mut b=[0;96];
    let n=legal(&g,s,&mut a);let m=auditor_menu(&g,s,&mut b);
    assert_eq!(n,2);assert_eq!(m,2);
    a[..n].sort();b[..m].sort();
    assert_eq!(a[..n],b[..m]);assert_eq!(a[..n],[77,214]);
    for k in [12,30]{
        let mut z=s;change_price(&g,&mut z,k);
        assert_eq!(z.h,s.h-one(k)+one(33));
        assert_eq!(z.x[SOURCE_ID]as usize,k+1);
        assert_eq!(z.x[FREE_COPY],34);assert_eq!(z.x[CHOICE],0);
        let d=generation_view(&g,&z).unwrap().unwrap();
        assert_eq!(price(d.cards[33],z,33),0);
        assert_eq!(price(d.cards[k],z,k),1);
        assert_eq!(d.n,34)
    }
}
