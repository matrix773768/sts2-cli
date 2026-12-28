#[test]
fn havoc_recall_is_not_a_future_pile(){
    let mut g=Game{enemy:120,n:4,..Game::default()};
    g.cards[0]=Card{kind:40,up:0,energy:1,hit:0,block:0,target:0};
    g.cards[1]=Card{kind:20,up:0,energy:1,hit:10,block:0,target:1};
    g.cards[2]=Card{kind:0,up:0,energy:1,hit:6,block:0,target:1};
    g.cards[3]=Card{kind:1,up:0,energy:1,hit:0,block:5,target:0};
    let mut s=State::default();s.x[0]=74;s.b=one(1);s.r=one(2)+one(3);
    for strict in [false,true]{
        let (d,v)=forced(&g,s,1,0,0,strict);
        assert_eq!(v.len(),1);
        let (u,w)=v[0];assert_eq!(w,d);
        assert_eq!((u.r,u.h,u.x[CHOICE],u.x[PARENT],u.x[WAIT]),(s.r,0,2,1,2));
        for a in [81,67,68]{
            let mut p=play(&g,u,a).state;
            if a!=81{
                assert_eq!(p.x[CHOICE],1);
                assert_eq!(count(p.r,0),0);
                p=play(&g,p,if a==67{68}else{81}).state;
            }
            assert_eq!(count(p.r,0),1);
            assert_eq!(p.h+p.r,s.r+1);
            assert_eq!((p.x[CHOICE],p.x[PARENT],p.x[WAIT]),(0,0,0));
        }
    }
}
#[test]
fn free_card_retains_repeat_count(){
    let mut g=Game{enemy:122,n:1,..Game::default()};
    g.cards[0]=Card{kind:4,up:0,energy:3,hit:32,block:0,target:1};
    let mut s=State::default();s.x[0]=90;s.h=1;s.x[CHEAP]=1;s.x[TWICE]=1;s.x[383]=245;
    let t=play(&g,s,88).state;
    assert_eq!((t.x[0],t.h,t.r,t.x[CHEAP],t.x[TWICE],t.x[E]),(26,0,1,0,0,0));
}
