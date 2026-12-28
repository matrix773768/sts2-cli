// One visible target. Hellraiser may draw a Pommel Strike which draws
// one more card *before* completion of the interrupted outer draw. The
// one allowed Pommel cannot recur during its own draw. If it reappears
// later on a reshuffle the count of outer draws still decreases.
use crate::*;

fn flatten_layer(parts:Vec<(u64,u64,Mass)>)->(u64,Mass){
    let mut common=1u64;
    let mut size=0u64;
    for (count,d,_)in &parts{
        assert!(*d>0);
        common=(common/gcd64(common,*d)).checked_mul(*d).unwrap();
        size=size.checked_add(*count).unwrap();
    }
    let den=size.checked_mul(common).unwrap();
    let mut v=Vec::<(State,u64)>::new();
    let mut ix=std::collections::HashMap::new();
    for (n,d,opts)in parts{
        let factor=(common/d).checked_mul(n).unwrap();
        for (s,w)in opts{
            let j=*ix.entry(s).or_insert_with(||{let j=v.len();v.push((s,0));j});
            v[j].1+=factor.checked_mul(w).unwrap();
        }
    }
    assert!(den>0);
    assert_eq!(v.iter().map(|x|x.1).sum::<u64>(),den);
    let g=v.iter().fold(den,|a,x|gcd64(a,x.1));
    for q in &mut v{q.1/=g;}
    (den/g,v)
}
pub(crate) fn sequence(g:&Game,mut m:Move,audit:bool)->(u64,Mass){
    assert!(g.enemy==BEAST && m.intents==0 && m.draw>0);
    let mut frontier=vec![(m.state,1)];
    while m.draw>0{
        m.draw-=1;
        let mut layer=Vec::new();
        for (mut s,weight)in frontier.drain(..){
            if s.won()||size(s.h)>=10||s.r|s.b==0{
                layer.push((weight,1,vec![(s,1)]));continue
            }
            if s.b==0{s.b=s.r;s.r=0}
            let input=if s.x[TOP]!=0{one(s.x[TOP]as usize-1)}else{s.b};
            let mut next=vec![];
            for (k,n)in items(input,audit){
                let mut t=s;
                take(&mut t.b,k);add(&mut t.h,k);
                if t.x[TOP]!=0{pop_top(&mut t)}
                if g.cards[k].kind==0 || has_strike(t,k){
                    assert!(matches!(g.cards[k].kind,0|6|12|13|26|48));
                    assert!(t.x[0]!=0);
                    // A blocked automatic play still removes the drawn
                    // Strike from hand. No hit, bonus, target or nested draw.
                    if t.x[RINGING]==2{
                        take(&mut t.h,k);add(&mut t.r,k);
                        next.push((n,1,vec![(t,1)]));continue
                    }
                    let old=t.x[CHEAP];t.x[CHEAP]=1+k as u8;
                    event(Event::AutoPlay);
                    let mut b=play(g,t,88);
                    b.state.x[CHEAP]=old;
                    assert_eq!((b.cost,b.state.x[CHOICE],b.state.x[FORK]),(0,0,0));
                    if b.draw>0{
                        assert!(g.cards[k].kind==6 && b.after==k && b.draw==1);
                        assert_eq!(count(b.state.h|b.state.b|b.state.r,k),0);
                        let (d,rows)=branches(g,b,audit);
                        next.push((n,d,rows));
                    }else{next.push((n,1,vec![(b.state,1)]))}
                }else{
                    next.push((n,1,vec![(t,1)]));
                }
            }
            let (d,rows)=flatten_layer(next);
            layer.push((weight,d,rows))
        }
        frontier=flatten_layer(layer).1;
    }
    let mut finish=Vec::new();
    for (s,w)in frontier{
        if s.won(){finish.push((w,1,vec![(s,1)]))}
        else{
            m.state=s;
            let (d,v)=plain_branches(g,m,audit);
            finish.push((w,d,v));
        }
    }
    flatten_layer(finish)
}

#[test]
fn outer_draw_waits(){
    let mut g=Game::default();g.enemy=BEAST;g.n=4;
    g.cards[0]=Card{kind:6,up:0,hit:9,energy:1,block:0,target:1};
    g.cards[1]=Card{kind:1,up:0,hit:0,energy:1,block:5,target:0};
    g.cards[2]=Card{kind:0,up:0,hit:6,energy:1,block:0,target:1};
    g.cards[3]=Card{kind:2,up:0,hit:8,energy:2,block:0,target:1};
    let mut s=State::default();
    s.x[0]=120;s.x[STRIKE_MASK]=5;s.x[ROOM]=BEAST;
    s.x[AUTOSTRIKE]=1;s.x[LENGTH]=245;
    s.b=one(0)+one(1)+one(2)+one(3);
    let mut m=Move::new(s);m.draw=2;
    for audit in [false,true]{
        let (d,v)=sequence(&g,m,audit);
        // A four-card deck, no reshuffle. Deal 2, or 3 if the
        // attack is seen in the first two. Half include Pommel.
        assert_eq!(v.iter().filter(|(t,_)|count(t.r,0)!=0).map(|x|x.1).sum::<u64>()*2,d);
        for (t,_)in &v{assert_eq!(size(t.h)+size(t.r),2+count(t.r,0));}
        // Single-Pommel draw with empty discard cannot draw itself.
        m.state.b=1;m.draw=1;
        let (f,o)=sequence(&g,m,audit);
        assert_eq!((f,o.len(),o[0].0.r),(1,1,1));
        m.state=s;m.draw=2;
        m.state.x[RINGING]=1;
        m.state.b=2*one(2);
        let (d,r)=sequence(&g,m,audit);
        assert_eq!((d,r.len(),r[0].0.x[0],r[0].0.r),(1,1,114,2*one(2)));
        m.state=s;
    }
}
