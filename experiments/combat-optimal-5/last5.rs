// One-of-seven template family on D0 without extra triggers. Register 159
// stores the number of attack/skills played before this or prior to activation.
const OMNI:u8=131;
const VOLLEY:u8=132;
const THINK:u8=133;
const PANACHE:u8=134;
const ROBOT:u8=135;
const PURITY:u8=136;
const MEMORY_TOP:u8=137;
const READY:usize=158;
const COUNTED:usize=159;
fn unit_card(g:&Game,kind:u8)->bool{
    (0..g.n).any(|j|g.cards[j].kind==kind)
}
fn redirect(g:&Game,z:&mut State,k:usize){
    if !unit_card(g,MEMORY_TOP){add(&mut z.r,k);return}
    if z.x[READY]>0&&z.x[COUNTED]==0{
        add(&mut z.b,k);push_top(z,k)
    }else{add(&mut z.r,k)}
    z.x[COUNTED]=1
}
fn follow_turn(g:&Game,z:&mut State){
    z.x[COUNTED]=0;
    // No draw sources other than the natural deal, no curses other than
    // an ethereal Ascender's Bane. Hence exactly five draws per deal.
    if z.x[READY]>0&&unit_card(g,ROBOT){
        z.x[READY]=3-z.x[READY];
        if z.x[READY]==1{z.x[E]+=1}
    }
}
fn splash(z:&mut State,j:usize,damage:u8,foe:u8)->u8{
    let mut loss=0;
    for i in 0..4{
        if i==j||z.x[loc(HP,i)]==0{continue}
        z.hit(i,damage);
        if foe==105&&spines(z.x[PH],i){
            loss+=2u8.saturating_sub(z.x[D]);z.x[D]=z.x[D].saturating_sub(2)
        }
    }
    loss
}
