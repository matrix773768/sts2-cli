pub const DISTRACT:u8=251;
pub const SHELVED:u8=249;
fn skill_at(id:u8)->Result<Card,Fault>{
    let (kind,energy,hit,block,target)=match id{
        /* CARDS */
        _=>return Err(Fault::Unsupported)
    };
    Ok(Card{kind,energy,hit,block,target,up:0})
}
#[test]
fn automatic_random_skill(){
    let mut g=Game::default();g.n=2;g.enemy=123;
    g.cards[0]=Card{kind:DISTRACT,up:0,hit:0,energy:1,target:0,block:0};
    g.cards[1]=Card{kind:41,up:0,hit:0,energy:1,target:1,block:0};
    let mut s=State::default();s.h=one(0)+one(1);s.x[HP]=132;s.x[E]=1;
    let m=play(&g,s,1);
    assert_eq!(m.state.x[E],0);
    assert_eq!(generation_mass(&m),Some(27));
    assert!(matches!(reveal_generation(&g,m,27),Err(Fault::Illegal)));
    let (_,v)=branches(&g,m,false);let (_,z)=branches(&g,m,true);
    let mut played=0;
    for i in 0..27{
        let (row,n)=v[i];assert_eq!(n,1);assert!(z.contains(&(row,n)));
        assert_eq!(row.x[LIVE],179+i as u8);assert_eq!(row.x[USED],1);
        let child=generation_view(&g,&row).unwrap().unwrap();
        if i==6{
            assert_eq!(row.x[CHEAP],0);
            assert_eq!(child.cards[2].kind,SHELVED);
            assert_eq!(count(row.h,2),1);
            continue
        }
        let k=row.x[CHEAP]as usize-1;
        assert_eq!(child.n,if i==25{2}else{3});
        assert!(skill(child.cards[k]));
        let mut a=[0;96];let mut b=[0;96];
        let p=legal(&child,row,&mut a);let q=auditor_menu(&child,row,&mut b);
        assert_eq!(p,q);assert!(a[..p].iter().all(|v|b[..q].contains(v)));
        assert_eq!(a[..p].contains(&88),child.cards[k].kind!=SHELVED);
        if a[..p].contains(&88){
            played+=1;
            let r=play(&child,row,88);
            assert_eq!(r.state.x[CHEAP],0);
            if i==25{assert_eq!(count(r.state.h,1),1)}
        }
    }
    assert_eq!(played,19);
}
