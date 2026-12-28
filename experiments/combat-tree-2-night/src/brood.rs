// Resume one draw at a time. Recombine only after the drawn card's
// listener, all its targets, and any spawn have FINISHED. No player
// decision exists inside this process. Incoming weights are a partition.
pub(crate) fn parasite(g:&Game,m:Move,audit:bool)->(u64,Mass){
    continue_draw(g,m,vec![(m.state,1)],audit)
}
pub(crate) fn continue_draw(g:&Game,mut m:Move,mut front:Mass,audit:bool)->(u64,Mass){
    assert_eq!(g.enemy,PHROG);
    while m.draw!=0{
        m.draw-=1;
        let mut waves=Vec::new();
        for (mut s,w)in front.drain(..){
            if s.won()||size(s.h)>=10||s.b|s.r==0{
                waves.push((w,1,vec![(s,1)]));continue
            }
            if s.b==0{s.b=s.r;s.r=0}
            let draw=if s.x[TOP]!=0{one(s.x[TOP]as usize-1)}else{s.b};
            let mut choices=vec![];
            for (k,n) in items(draw,audit){
                let mut t=s;
                take(&mut t.b,k);add(&mut t.h,k);
                if t.x[TOP]!=0{pop_top(&mut t)}
                if g.cards[k].kind!=0 && !has_strike(t,k){
                    choices.push((n,1,vec![(t,1)]));continue
                }
                assert!(matches!(g.cards[k].kind,0|12|13|26|48));
                let old=t.x[CHEAP];
                t.x[CHEAP]=k as u8+1;
                let mut targets=vec![];
                for v in 0..4{
                    let j=if audit{3-v}else{v};
                    if t.x[loc(HP,j)]==0{continue}
                    event(Event::AutoPlay);
                    let mut z=play(g,t,if j==3{93}else{88+j as u8});
                    z.state.x[CHEAP]=old;
                    assert_eq!((z.cost,z.state.x[CHOICE]),(0,0));
                    if z.state.x[FORK]==BROOD{
                        assert_eq!(z.state.x[NEST],0);
                        let (d,v)=spawn_mass(g,z,audit);
                        assert_eq!(d,120);
                        targets.push((1,d,v));
                    }else{
                        assert_eq!((z.draw,z.state.x[FORK]),(0,0));
                        targets.push((1,1,vec![(z.state,1)]))
                    }
                }
                assert!(!targets.is_empty());
                let (d,t)=flatten_layer(targets);
                choices.push((n,d,t));
            }
            let (d,c)=flatten_layer(choices);
            waves.push((w,d,c))
        }
        front=flatten_layer(waves).1;
    }
    let mut layer=Vec::new();
    for (s,w) in front{
        if s.won(){layer.push((w,1,vec![(s,1)]));continue}
        m.state=s;
        let (d,y)=plain_branches(g,m,audit);
        layer.push((w,d,y))
    }
    flatten_layer(layer)
}
#[test]
fn split_between_two_strikes(){
    let mut g=Game{enemy:PHROG,n:2,..Game::default()};
    g.cards[0]=Card{kind:0,hit:6,up:0,energy:1,target:1,block:0};
    g.cards[1]=Card{kind:1,hit:0,up:0,energy:1,target:0,block:5};
    for reverse in [false,true]{
        let mut s=State::default();s.x[0]=5;s.x[AUTOSTRIKE]=1;s.b=2;
        let mut m=Move::new(s);m.draw=2;
        let (d,v)=branches(&g,m,reverse);
        assert_eq!(d,480);assert_eq!(v.len(),480);
        let mut at=[0u64;4];
        for (z,w) in v{
            assert_eq!((z.x[PH],z.r,z.h,z.b,w),(2,2,0,0,1));
            let hits=(0..4).filter(|&i|z.x[loc(HP,i)]<18).collect::<Vec<_>>();
            assert_eq!(hits.len(),1);
            at[hits[0]]+=w;
        }
        assert_eq!(at,[120;4]);
        s.x[0]=0;s.x[FORK]=BROOD;s.x[NEST]=1;s.b=1;
        let mut m=Move::new(s);m.draw=1;
        let (d,v)=branches(&g,m,reverse);
        assert_eq!(d,480);assert_eq!(v.len(),480);
        assert!(v.iter().all(|(z,w)|z.r==1 && z.b==0 && z.x[PH]==2 && *w==1));
    }
}
