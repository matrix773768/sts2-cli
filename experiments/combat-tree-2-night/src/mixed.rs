// This variant is used only for 14 opening recipes with exactly one
// Infernal Blade, no other Rampage, one colorless vial, one enemy.
// Before choosing from a visible menu, save an earlier attack in the
// otherwise unused Soul phase byte. There is room for both results.
fn mixed(s:&State)->bool{pair_domain(s) && s.x[PAIR_SPEC]>>4==14}
#[test]
fn both_orders_keep_two_distinct_free_copies(){
    let mut g=Game{enemy:204,n:14,..Game::default()};
    g.cards[0]=Card{kind:BLADE,up:0,energy:1,hit:0,block:0,target:0};
    let mut s=State::default();s.x[PAIR_SPEC]=224;
    s.x[ROOM]=204;s.x[0]=233;s.x[120]=80;s.x[121]=80;s.x[E]=3;
    s.x[POT]=WHITE;s.h=1;
    for id in 1..=33{
        let x=blade_grant(&g,s,id).unwrap();
        assert!(blade_grant(&g,x,id).is_err());
        for white in 128..=178{
            if catalog_at(white).is_err(){continue}
            let b=blade_grant(&g,s,white).unwrap();
            for (a,c) in [(x,white),(b,id)]{
                let v=pair_view(&g,&a).unwrap();
                let t=blade_grant(&v,a,c).unwrap();
                assert_eq!(t,blade_grant(&g,a,c).unwrap());
                let view=pair_view(&v,&t).unwrap();
                assert_eq!(view.n,16);
                assert_eq!(size(t.h),3);
                assert_eq!(u8::from(t.x[CHEAP]!=0)+u8::from(t.x[PAIR_FREE]!=0),1+u8::from(id!=33));
                assert!(blade_grant(&g,t,id).is_err());
                let mut e=[0;96];let mut f=[0;96];
                let i=legal(&view,t,&mut e);let j=auditor_menu(&view,t,&mut f);
                e[..i].sort();f[..j].sort();assert_eq!(e[..i],f[..j]);
            }
        }
    }
    for i in [1,33]{
        let y=blade_grant(&g,s,i).unwrap();
        let v=pair_view(&g,&y).unwrap();
        let m=play(&v,y,82);
        let (den,mut law)=resolve_market(&v,m).unwrap();
        assert_eq!(den,WHITE_DEALS);
        assert!(law.len()>3);
        for q in 0..den{
            let t=reveal_generation(&v,m,q).unwrap();
            assert_eq!(pair_view(&g,&t).unwrap().cards[14],attack_at(i).unwrap());
            let outcome=choose_offer(&v,t,pickup(&v,t).unwrap()).unwrap().state;
            assert_eq!((outcome.x[LIVE],outcome.x[VAPOR]),(i,0));
            let index=law.iter().position(|(z,_)|*z==outcome).unwrap();
            law[index].1-=1;
        }
        assert!(law.iter().all(|p|p.1==0));
    }
}
