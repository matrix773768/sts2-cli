// Two Infernal Blades in a bounded single-target profile. Rebuild from the
// immutable physical opening, including when called on an already active view.
// The room-exclusive bytes hold base dimensions, second result and second free
// marker. A nonzero marker names a hand slot plus one, never a hidden identity.
const PAIR_SPEC:usize=381;
const PAIR_CARD:usize=382;
pub(crate) const PAIR_FREE:usize=383;
pub(crate) fn pair_domain(s:&State)->bool{
    s.x[ROOM]==204 && s.x[PAIR_SPEC]!=0
}
fn pair_view(g:&Game,s:&State)->Result<Game,Fault>{
    let mut v=g.clone();
    if g.razor || g.enemy!=204{return Err(Fault::Unsupported)}
    v.n=(s.x[PAIR_SPEC]>>4)as usize;
    v.strikes=s.x[PAIR_SPEC]&15;
    if !(1..=12).contains(&v.n)||g.n<v.n{return Err(Fault::Limit)}
    for id in [s.x[LIVE],s.x[PAIR_CARD]]{
        if id==0{continue}
        let c=attack_at(id)?;
        if !v.cards[..v.n].contains(&c){
            // Rampage needs a second damage class even with identical prints.
            // They are coalesced whenever equal and split only on a gain.
            for _ in 0..if c.kind==17{2}else{1}{
                if v.n==TYPES{return Err(Fault::Limit)}
                v.cards[v.n]=c;v.n+=1;
            }
        }
        v.strikes+=strike(c.kind) as u8;
    }
    Ok(v)
}
fn blade_grant(g:&Game,mut s:State,id:u8)->Result<State,Fault>{
    if s.x[PAIR_CARD]!=0 || s.x[FORK]!=0 || s.x[CHOICE]!=0 || size(s.h)>=10{
        return Err(Fault::Limit)
    }
    let c=attack_at(id)?;
    if s.x[LIVE]==0{s.x[LIVE]=id}else{s.x[PAIR_CARD]=id}
    let v=pair_view(g,&s)?;
    let k=if c.kind==17{fresh_growth(&v,&mut s,v.n)}
          else{v.cards[..v.n].iter().position(|&t|t==c).ok_or(Fault::Illegal)?};
    if strike(c.kind){s.x[STRIKE_MASK+k/8]|=1<<(k%8)}
    add(&mut s.h,k);
    if c.kind!=WIND{
        if s.x[CHEAP]==0{s.x[CHEAP]=k as u8+1}
        else{s.x[PAIR_FREE]=k as u8+1}
    }
    Ok(s)
}
#[test]
fn pair_support_and_debits(){
    let mut g=Game{n:2,enemy:204,..Game::default()};
    g.cards[0]=attack_at(9).unwrap();
    g.cards[1]=Card{kind:BLADE,up:1,energy:0,hit:0,block:0,target:0};
    let mut s=State::default();
    s.h=one(0)+2*one(1);
    s.x[ROOM]=204;s.x[PAIR_SPEC]=32;s.x[0]=233;s.x[3]=12;
    s.x[120]=80;s.x[121]=80;s.x[18]=3;s.x[ASH]=1;
    s.x[STACKS]=1;s.x[STOMP]=1;s.x[USED]=1;
    let m=play(&g,s,5);
    assert_eq!(generation_mass(&m),Some(33));
    for i in 0..33{
        let x=reveal_generation(&g,m,i).unwrap();
        let g1=pair_view(&g,&x).unwrap();
        let m2=play(&g1,x,5);
        assert_eq!(generation_mass(&m2),Some(33));
        for j in 0..33{
            let y=reveal_generation(&g,m2,j).unwrap();
            assert_eq!(y,reveal_generation(&g1,m2,j).unwrap());
            let v=pair_view(&g,&y).unwrap();
            assert_eq!(size(y.h),3);
            assert_eq!(v.strikes, u8::from(strike(attack_at(1+i as u8).unwrap().kind))+u8::from(strike(attack_at(1+j as u8).unwrap().kind)));
            assert_eq!(u8::from(y.x[CHEAP]!=0)+u8::from(y.x[PAIR_FREE]!=0),u8::from(i!=32)+u8::from(j!=32));
            let mut a=[0;96];let mut b=[0;96];
            let n=legal(&v,y,&mut a);let q=auditor_menu(&v,y,&mut b);
            a[..n].sort();b[..q].sort();
            assert_eq!(a[..n],b[..q]);
            assert!(a[..n].contains(&1));
            assert!(blade_grant(&v,y,1).is_err());
            if i==8 && j==8{
                assert!(a[..n].contains(&88)&&!a[..n].contains(&93));
                let x=play(&v,y,88).state;
                assert_eq!(x.x[E],3);assert_eq!(x.x[CHEAP],1);assert_eq!(x.x[PAIR_FREE],0);
                let w=play(&v,x,88).state;
                assert_eq!(w.x[E],3);assert_eq!(w.x[CHEAP],0);assert_eq!(count(w.h,0),1);
                assert_eq!(play(&v,w,1).state.x[E],2);
            }
            if i==8 && j==2{
                let m=play(&v,y,93);
                assert_eq!(m.state.x[E],3);
                assert_eq!(m.state.x[CHEAP],1);
                assert_eq!(m.state.x[PAIR_FREE],0);
                let done=play(&v,y,0);
                assert_eq!(done.state.x[PAIR_FREE],0);
                assert_eq!(done.state.x[CHEAP],0);
            }
        }
    }
}
