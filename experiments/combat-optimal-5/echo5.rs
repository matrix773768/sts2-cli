// Play-count modifiers stack additively. Resolve every copy (including
// debuffs and changed Strength) before the single paid card is discarded.
// The checked domain excludes on-play listeners, draw and new choices.
const DUPLICATE:usize=110;
const FOE_STR:usize=111;
const SPIRAL:u8=55;
const FIGHT:u8=56;
const TWO_BURNS:u8=49;
fn repeat_card(g:&Game,mut s:State,a:u8,k:usize)->Move{
    let c=g.cards[k];
    let j=((a-1)%4)as usize;
    let bonus=u8::from(s.x[TWICE]>0&&c.hit!=0);
    s.x[TWICE]-=bonus;
    let times=1+u8::from(c.kind==SPIRAL)+u8::from(s.x[DUPLICATE]>0)+bonus;
    assert!(matches!(c.kind,0|1|2|4|5|12|13|16|24|CINDER|SPIRAL|FIGHT|39|47|ROCK|23));
    assert!(s.x[HORN]==0&&s.x[FAN]==0&&s.x[LETTER]==0&&s.x[ASH]==0&&s.x[PAPER]==0);
    s.x[DUPLICATE]=s.x[DUPLICATE].saturating_sub(1);
    let mut cnt=0;
    for n in 0..times{
        if n>0{add(&mut s.h,k);s.x[E]+=price(c,s,k)}
        let out=play_inner(g,s,a);
        if out.state.won(){return out}
        assert_eq!(out.cost,0);
        s=out.state;
        if s.x[FORK]==CINDER{
            s.x[FORK]=0;cnt+=1
        }else{
            assert!(out.draw==0&&s.x[CHOICE]==0);
            take(&mut s.r,k);
        }
        // Iron Wave still grants block on replay even after the first hit kills.
        if c.target==1&&s.x[loc(HP,j)]==0&&!matches!(c.kind,5|47){break}
    }
    let mut z=Move::new(s);
    if cnt==0{add(&mut z.state.r,k)}
    else{
        z.draw=1;z.after=k;
        z.state.x[FORK]=if cnt==1||size(s.h)==1{CINDER}else{TWO_BURNS}
    }
    z
}
fn dual_exhaust(mut s:State,k:usize,verify:bool)->(u64,Mass){
    let den=size(s.h)as u64;
    let mut parts=vec![];
    add(&mut s.r,k);s.x[USED]=1;
    for (i,w)in items(s.h,verify){
        let mut y=s;take(&mut y.h,i);
        for (j,z)in items(y.h,verify){
            let mut x=y;take(&mut x.h,j);merge(&mut parts,x,w*z)
        }
    }
    (den*(den-1),parts)
}
