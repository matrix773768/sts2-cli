// When the player is picking a subset, independent picks are public and
// deterministic until confirm. Plan whole multisets and stop at the first
// reveal. At deployment disclose just the next primitive under that plan;
// if control returns earlier, the new public selection is replanned.
fn slate(g:&Game,s:State,core:Vec<Front>,z:&mut PorStats)->Vec<Front>{
    if s.x[CHOICE]!=REDRAW || pile_n(s.h)>6 || s.x[121]>0 {return core}
    let mut out=Vec::new();
    for f in core.iter().copied(){
        if f.m.state.x[CHOICE]!=REDRAW{out.push(f)}
    }
    fn walk(g:&Game,s:State,min:u8,len:u8,path:u128,out:&mut Vec<Front>,z:&mut PorStats){
        let mut b=[0;96];let n=legal(g,s,&mut b);
        z.legal+=1;
        for &a in &b[..n]{
            if a<min || a==81&&len==0{continue}
            assert!((65..=81).contains(&a));
            let m=play(g,s,a);
            z.edges+=1;
            let p=path | ((a as u128)<<(8*len));
            assert!(m.cost==0 && !m.turn);
            if m.state.x[CHOICE]==REDRAW{
                assert_eq!(m.draw,0);
                walk(g,m.state,a,len+1,p,out,z)
            }else{
                let f=Front{m,spent:0,path:p,len:len+1,turns:0,carry:()};
                if !out.iter().any(|&u|!different(f,u)){out.push(f)}
            }
        }
    }
    walk(g,s,65,0,0,&mut out,z);
    if out.is_empty() {core}else{out}
}
fn verify_slate(g:&Game,s:State,f:Front){
    if s.x[CHOICE]==REDRAW && (65..=80).contains(&(f.path as u8))&&f.len>1{
        let p=path9(f);let mut z=s;
        for &a in &p[..p.len()-1]{
            assert_eq!(z.x[CHOICE],REDRAW);z=play(g,z,a).state;
        }
        let (m,c)=advance(g,s,&p,true);
        assert!(m==f.m && c==f.spent as u64 && m.state.x[CHOICE]!=REDRAW);
        verify_word(g,s,boundary(g,s,f))
    }else{verify_word(g,s,f)}
}

// High energy, choices and ongoing setup can create many interacting plays.
// Compare spending a large menu there to the pure subset proposal.
fn blend(p:&mut Propose,s:State,alg:usize,z:&mut PorStats)->Option<Vec<Front>>{
    if alg<=6{return por_plan(p,s,alg,z)}
    let energy=s.x[18];
    let rich=energy>=4;
    let must=s.x[CHOICE]!=0;
    let tact=rich||must||s.x[71]>0||s.x[38]>0;
    if alg==11 || alg==7 && rich || alg==8 && tact || alg==12 && rich{
        return inventory(p,s,if alg==8{5}else if alg==12{11}else{2},180)
    }
    let mut a=por_plan(p,s,if matches!(alg,8|12|14){5}else{3},z)?;
    let cap=match alg{13=>12,14=>28,15=>54,_=>180};
    // The additional search has a strict expansion cap. Reuse the
    // ordinary inventory for actual choices, not every high energy deal.
    let broad=alg>=13 && !must && (tact||energy>0&&pile_n(s.h)>=3&&p.game.enemy==109);
    if broad || alg==9 && tact || alg==10&&(tact||energy>0&&pile_n(s.h)>=3&&p.game.enemy==109){
        if a.iter().any(|v|v.m.state.won() && !loss(&v.m.state) && v.spent==0){return Some(a)}
        let b=inventory(p,s,3,cap)?;
        for y in b{
            if y.m.state.won() && !loss(&y.m.state) && y.spent==0{return Some(vec![y])}
            if !a.iter().any(|&x|!different(x,y)){a.push(y)}
        }
    }
    Some(a)
}

// Three scalar 0/1 knapsacks in parallel. The printed card, ordinary
// strength, a visible vulnerable target and available energy define a
// **descriptor**. None of it is used for equality, execution or pruning.
fn basket(g:&Game,s:&State)->(u32,u32,u32){
    let x=&s.x;
    let e=usize::from(x[18].min(5));
    let mut scores=[[0u32;3];6];
    let mut z=s.h;
    let mut min_hp=u32::MAX;let mut danger=0;
    for j in 0..5{
        if x[HP[j]]==0{continue}
        let life=i32::from(x[HP[j]])+block_at(s,j)+if j==0{i32::from(x[374])}else{0};
        let hp=if x[VUL[j]]>0{(life*2+2)/3}else{life};
        min_hp=min_hp.min(hp.max(1)as u32);
        danger+=enemy_now(g,s,j);
    }
    let gap=(danger-shield_now(s)-i32::from(x[168])).max(0)as u32;
    while z!=0{
        let j=z.trailing_zeros()as usize/8;
        let n=count(z,j);z&=!(255*one(j));
        let c=g.cards[j];
        let a=if c.hit==0{0}else{u32::from(c.hit)+u32::from(x[17]).min(12)};
        let b=u32::from(c.block);
        let gain=[a,b,2*a+3*b];
        for r in 0..n{
            let slot=if r==0 && usize::from(x[38])==j+1 || a>0&&x[71]>0{0}else{usize::from(c.energy)};
            for k in (slot..=e).rev(){
                for f in 0..3{scores[k][f]=scores[k][f].max(scores[k-slot][f]+gain[f]);}
            }
        }
    }
    let [a,b,c]=scores[e];
    ((a/7)*2+u32::from(a>=min_hp),(b/6)*2+u32::from(b>=gap),c/24)
}
