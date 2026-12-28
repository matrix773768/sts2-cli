use crate::facts5::{Facts,name,pair};
fn math_facts(g:&Game,m:Move)->Facts{
    let s=m.state;
    if s.won(){return Facts::default()}
    let x=&s.x;
    let mut r=Facts::new();
    r.hero(x[121]>0,x[120]as i32,x[121]as i32,x[18]as i32,(x[19]as i32)+256*x[157]as i32,0);
    r.pending(if x[CHOICE]>0{"choice"}else if m.turn{"start"}else if m.draw>0{"draw"}else{"random"},
        m.draw as i32,"",-1);
    // m.cost and incoming are never supplied as features.
    if m.after<TYPES{r.term(0,7200,m.after as u32,1.)}
    if m.intents>0 {r.term(0,7201,m.intents as u32,1.)}
    r.term(1,7202,g.enemy as u32,1.);
    r.term(1,7203,pair(g.enemy as u32,x[12]as u32),1.);
    for j in 0..if g.enemy==140{5}else{4}{
        let i=|n:usize|if j<3{n*3+j}else if j==3{57+n}else{233+n};
        if x[i(0)]==0 && j>0{continue}
        let id=enemy5(g.enemy,j);
        let ph=x[12]as u32;
        let (d,h)=intent5(g,s,j);
        let hp=x[i(0)]as i32;
        r.enemy(j as u32,id,hp,0,x[i(1)]as i32,d as i32,h as i32,ph);
        for (col,k)in [(2,"Vulnerable"),(3,"Weak")]{if x[i(col)]>0{
            r.power(11+j as u32,k,x[i(col)]as i32,pair(id,ph))
        }}
        if j==0 && matches!(g.enemy,0|18)&&x[14]>0{r.power(11,"Artifact",x[14]as i32,pair(id,ph))}
        if g.enemy==140{
            for k in [242,247,252,257,262,267]{r.term(2,7300+k as u32,pair(j as u32,x[j+k]as u32),1.)}
        }
    }
    for (i,n)in [(15,"Weak"),(16,"Vulnerable"),(17,"Strength"),(22,"NoDraw"),(31,"Thorns"),(32,"Dexterity"),(34,"Ritual"),
        (35,"Rage"),(36,"SetupStrike"),(39,"Vigor"),(50,"Inferno"),(143,"FeelNoPain"),(145,"DemonForm"),(148,"Rupture"),(187,"FlexPotion")]{
        if x[i]>0{r.power(10,n,x[i]as i32,0)}
    }
    for (i,t) in [(295,3),(302,2),(303,1)]{for _ in 0..x[i]{r.bomb(t,x[296]as i32)}}
    for (i,n)in [(47,"OrnamentalFan"),(48,"Orichalcum"),(178,"Shuriken"),(179,"Kunai")]{
        if x[i]>0{r.thing(9,n,Some(x[i]as i32-1),0)}
    }
    for (i,k)in [x[26],x[158]].iter().enumerate(){
        if *k!=0{
            let n=POTS5[*k as usize];r.thing(8,n,None,i as u32);r.term(1,7400+i as u32,*k as u32,1.);
        }
    }
    // Compact public rule counters. Include exact nonzero bytes by schema slot,
    // no global accumulated payment or history of search/visits.
    for (i,&b)in x.iter().enumerate().skip(12){
        if b==0 || matches!(i,15..=19|26|31..=32|53..=60|120..=121|158|233..=236|295..=296|302..=303){continue}
        r.term(0,8000+i as u32,b as u32,1.);
        if matches!(i,12..=14|61|63|377){r.term(1,9000+i as u32,pair(g.enemy as u32,b as u32),1.)}
    }
    let tmp=generation_view(g,&s).ok().flatten();
    let game=tmp.as_ref().unwrap_or(g);
    let pins=[x[23],x[53],x[54],x[55],x[56]];
    let mut zones=[s.h,s.b,s.r];
    for k in 0..game.n{
        let c=game.cards[k];let id=LABEL5.get(c.kind as usize).copied().unwrap_or("");
        let variant=if id.is_empty() || game.bins[k]!=0 {pair(1+c.kind as u32,game.bins[k]as u32)}else{0};
        let mut add=|zone:u32,pos:u32,count:i32,deal:bool|{
            if count<=0{return}
            let p=show5(game,s,k,deal);
            r.card(zone,pos,id,count,c.up as i32,p as i32,c.energy as i32,c.hit as i32,c.block as i32,c.target as u32,variant);
        };
        for (i,&a) in pins.iter().enumerate(){if a as usize==k+1{
            assert!(count(zones[1],k)>0);
            zones[1]-=one(k);add(5,1+i as u32,1,false)
        }}
        if x[38]as usize==k+1 && count(zones[0],k)>0{zones[0]-=one(k);add(0,0,1,true)}
        for (j,b)in zones.iter().enumerate(){add(j as u32,0,count(*b,k)as i32,false)}
        if x[27]as usize==k+1{add(4,1,1,false)}
    }
    r
}
fn dump5(g:&Game,x:&mut Tokens,out:&mut impl Write){
    let s=read_state(x);let n:usize=num(x);
    for _ in 0..n{
        let path:u128=num(x);let len:usize=num(x);let bill:u64=num(x);let key:u64=num(x);
        let (m,c)=advance(g,s,&path.to_le_bytes()[..len],true);
        assert_eq!((c,code10(m.state)),(bill,key));
        math_facts(g,m).write(out);
    }
    out.flush().unwrap()
}
