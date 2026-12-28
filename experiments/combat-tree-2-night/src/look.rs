//! Read-only rule queries used by the subset proposer.
use crate::*;
#[inline]
pub fn price_at(g:&Game,s:&State,k:usize,free:bool)->u8{
    let c=printed(g,*s,k);
    if free {grant_cost(*s,c)} else {price(c,*s,k)}
}
#[inline]
pub fn pile_n(b:Bag)->u8{size(b)}
#[inline]
pub fn enemy_now(g:&Game,s:&State,j:usize)->i32{
    let (h,n)=intent_damage(g.enemy,*s,j);
    i32::from(h)*i32::from(n)
}
#[inline]
pub fn block_at(s:&State,j:usize)->i32{i32::from(s.x[loc(SHIELD,j)])}
#[inline]
pub fn shield_now(s:&State)->i32{i32::from(armor(&s.x))}
#[inline]
pub fn por_power(g:&Game,s:&State,k:usize)->bool{persistent(printed(g,*s,k).kind)}
pub fn plain_shuffle(m:&Move)->bool{
    // A plain deal needs the discard pile only after consuming all draws
    // available in the pre-shuffle bag, including any known top cards.
    m.state.x[FORK]==0 && m.draw.min(10-size(m.state.h))>size(m.state.b) && m.state.r!=0
}
