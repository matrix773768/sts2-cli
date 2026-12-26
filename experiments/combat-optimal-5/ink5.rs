// Inklet JAB lanes alternate. Bits in PH specify which lanes rolled
// WHIRLWIND instead of GAZE. Inactive bits are not sampled.
const INK:u8=119;
const SLIP:usize=82;
const PLATE:usize=83;
const CLEAT:usize=84;
const INK_PHASE:usize=85;
const DEFER:usize=86;
const MARK:usize=88;
const PLAN_CARD:u8=51;
const SALE:u8=52;
fn ink_attack(s:State,j:usize)->(u8,u8){
    let x=s.x;
    if (j==1)==(x[INK_PHASE]>0){return (4,1)}
    if (x[PH]>>j)&1!=0{(3,3)}else{(11,1)}
}
fn ink_turn(y:&mut [u8;KEYS])->u8{
    y[INK_PHASE]^=1;y[PH]=0;
    let mut opts=1u8;
    for j in 0..3{
        if y[j]>0&&(j==1)!=(y[INK_PHASE]>0){opts|=opts<<(1<<j)}
    }
    opts
}
fn discount_hand(g:&Game,s:&mut State){
    for j in 0..g.n{
        let c=g.cards[j];let n=count(s.h,j);
        if n==0||c.hit==0||c.kind==SALE{continue}
        if c.kind==0&&(0..g.n).any(|k|g.cards[k].kind==SALE&&g.cards[k].up==c.up){
            let alt=(0..g.n).find(|&k|g.cards[k].kind==SALE&&g.cards[k].up==c.up).unwrap();
            for _ in 0..n{take(&mut s.h,j);add(&mut s.h,alt)}
        }else{
            assert_eq!(n,1);
            s.x[MARK+j]=(s.x[MARK+j]+1).min(c.energy)
        }
    }
}
// Stacked discounts on a one-cost Strike are equivalent to one. The
// alternate bin goes back into the base group as the card is played.
fn after_use(g:&Game,z:&mut State,j:usize)->usize{
    z.x[MARK+j]=0;
    if g.cards[j].kind!=SALE{return j}
    (0..g.n).find(|&k|g.cards[k].kind==0&&g.cards[k].up==g.cards[j].up).unwrap()
}
