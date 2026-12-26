// Closed whitelist for a deterministic fragment. Fresh per public state, never
// persisted in the position. All other lanes, including future fields, veto.
const fn policy_mask()->[u8;KEYS]{
    let mut a=[255;KEYS];
    let mut i=0;
    while i<20 {a[i]=0;i+=1}
    a[POT]=0;a[STRIKE_MASK]=0;a[STRIKE_MASK+1]=0;
    a[DEX]=0;a[TOP]=0;a[USED]=0;a[NO_DRAW]=0;
    a[31]=0; // retaliation on enemy hits only
    a
}
#[inline]
fn simple(g:&Game,s:&State)->bool{
    if g.razor || !matches!(g.enemy,0|4|7|18|19|100..=104|108|112|124|125){return false}
    const MASK:[u8;KEYS]=policy_mask();
    let mut veto=0;
    for i in 20..KEYS {veto|=s.x[i]&MASK[i]}
    veto==0
}
// Same fact store. Only touch hand, discard and a few scalar lanes.
// legals were checked by the generic menu before entry.
#[inline]
fn short(g:&Game,mut s:State,a:u8)->Move{
    let k=((a-1)/4)as usize;
    let j=((a-1)%4)as usize;
    let c=g.cards[k];
    take(&mut s.h,k);s.x[E]-=c.energy;
    if c.block>0{
        let b=c.block+s.x[DEX];
        s.x[D]+=if g.enemy==18 && s.x[PH]==2{b*3/4}else{b};
    }
    if c.hit!=0{
        let v=s.x[VUL+j]>0;
        let power=c.hit as u16+s.x[STR]as u16+
            if c.kind==13{(2+c.up as u16)*g.strikes as u16}else{0};
        let scale=if g.enemy==103&&s.x[PH]!=0{70}else if s.x[PW]>0{75}else{100};
        let n=strike_points(power,scale,v);
        let op=effect(c.kind,c.up,c.energy,c.hit,c.block,v);
        for _ in 0..op.hits{
            let (hp,shield)=absorb(s.x[j],s.x[SHIELD+j],n);
            s.x[j]=hp;s.x[SHIELD+j]=shield;
            if hp==0{
                s.x[SHIELD+j]=0;s.x[VUL+j]=0;s.x[WEAK+j]=0;
                if s.won(){return Move::new(s)}
                break
            }
        }
        if s.x[j]>0 && op.vulnerable>0{
            if matches!(g.enemy,0|18)&&s.x[GATE]!=0{s.x[GATE]-=1}
            else{s.x[VUL+j]+=op.vulnerable}
        }
    }
    add(&mut s.r,k);
    Move::new(s)
}
#[inline]
fn usable(g:&Game,ok:bool,a:u8)->bool{
    ok && (1..=64).contains(&a) && matches!(g.cards[((a-1)/4)as usize].kind,0|1|2|4|5|11|12|13)
}
fn same_move(a:Move,b:Move){
    assert_eq!((a.state,a.cost,a.turn,a.after,a.draw,a.intents),
               (b.state,b.cost,b.turn,b.after,b.draw,b.intents))
}
