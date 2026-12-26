// Transform the snapshot of all Attacks, including cards whose prior
// identity vanishes. Admitted decks exclude persistent cost and damage mods.
const GIANT:usize=150;
const TWICE:usize=151;
const COLOSSUS:u8=93;
const ONE_TWO:u8=94;
const PRIMAL:u8=95;
const ROCK:u8=96;
const DRUM:u8=97;
fn boulders(g:&Game,z:&mut State){
    let dest=(0..g.n).find(|&j|g.cards[j].kind==ROCK).unwrap();
    let mut n=0;
    for j in 0..g.n{
        if g.cards[j].hit==0{continue}
        if z.x[CHEAP]==j as u8+1{z.x[CHEAP]=0}
        n+=count(z.h,j);
        z.h-=one(j)*count(z.h,j)as u128
    }
    z.h+=one(dest)*n as u128
}
