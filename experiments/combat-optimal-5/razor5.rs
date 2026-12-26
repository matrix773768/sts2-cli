// Singleton upgrades keep the old bag index. Duplicate types split off
// an explicit upgraded counter, so replay identities never become interchangeable
// across level or price. Resolve printed effects at the pre-play level.
const EDGE:usize=136;
const PRE_SWORD:usize=138;
const BLADE:u8=76;
fn printed(g:&Game,s:State,k:usize)->Card{
    if g.razor && s.x[EDGE+k/8]&(1<<(k%8))!=0{g.plus[k]}else{g.cards[k]}
}
fn hone(g:&Game,s:&mut State,k:usize)->usize{
    if !g.razor||g.plus[k].up==0||g.cards[k].up!=0{return k}
    let dest=g.bins[k]as usize;
    if dest==k{s.x[EDGE+k/8]|=1<<(k%8)}
    dest
}
