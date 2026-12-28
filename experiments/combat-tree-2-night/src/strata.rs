// One Blade makes at most one new positive-cost instance. When it repeats
// a one-cost printed attack, use the grant's spare type for the zero-price
// class. No physical copy identity enters state equality.
fn price_duplicate(g:&Game,c:Card,j:usize)->bool {
    matches!(g.enemy,122|MATRON) && g.n<TYPES && !g.razor && j<g.n
    && matches!(c.kind,23|29|48|73) && c.energy==1 && c.up==0
    && g.cards[..g.n].iter().any(|a|a.kind==PLAN_CARD)
    && g.cards[..g.n].iter().any(|a|a.kind==76)
    && !g.bins[..g.n].contains(&(1+j as u8))
}
fn partition_price(s:&mut State,j:usize,k:usize){
    assert!(s.x[MARK+j]<=1 && s.x[MARK+k]==0 && count(s.h|s.r|s.b,k)==0);
    if s.x[MARK+j]>0{
        for bin in [&mut s.h,&mut s.b,&mut s.r]{
            for _ in 0..count(*bin,j){take(bin,j);add(bin,k)}
        }
        for i in [TOP,TAIL,TAIL+1,TAIL+2,TAIL+3]{
            if s.x[i]==1+j as u8{s.x[i]=1+k as u8}
        }
        s.x[MARK+j]=0
    }
    if has_strike(*s,j){s.x[STRIKE_MASK+k/8]|=1<<(k%8)}
    s.x[MARK+k]=1;
}
#[test]
fn grant_and_plan(){
    for id in [2,17,20,29]{
        let mut g=Game{n:3,enemy:MATRON,..Game::default()};
        let c=attack_at(id).unwrap();g.cards[0]=c;
        g.cards[1].kind=PLAN_CARD;g.cards[2].kind=76;
        assert!(price_duplicate(&g,c,0));
        for kind in 0..6{
            let mut s=State::default();s.x[0]=150;
            s.x[MARK]=kind%2;
            match kind/2{
                0=>s.h=1,1=>s.r=1,_=>{s.b=1;s.x[TOP]=1}
            }
            let mut t=give(&g,s,id).unwrap();
            let child=generation_view(&g,&t).unwrap().unwrap();
            assert_eq!(child.n,4);
            assert_eq!(t.x[CHEAP],1);
            assert_eq!(t.x[MARK],0);
            if kind==5{assert_eq!(t.x[TOP],4)}
            discount_hand(&child,&mut t);
            assert_eq!(t.x[CHEAP],4);
            assert_eq!(t.h,one(3)*(1+u128::from(kind<2)));
            assert_eq!(t.x[MARK+3],1);
            let copy=t;
            discount_hand(&child,&mut t);
            assert_eq!(copy,t);
            assert_eq!(after_use(&child,&mut t,3),0);
            assert_eq!(t.x[MARK+3],1);
        }
        g.cards[1].kind=1;
        assert!(!price_duplicate(&g,c,0));
    }
}
