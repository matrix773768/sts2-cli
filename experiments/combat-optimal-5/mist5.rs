// Weighted simultaneous deal/intent reveal. Two distinct SWIPE phases
// display the same damage but have different next-state kernels. The public
// history of moves resolves which phase the actor is in.
const WOUNDED:usize=80; // 0 irrelevant, 1 armed, 2 saw actual HP loss
const FROST:usize=81;
const FOG:u8=118;
fn phase_sum(i:u8,mask:u8)->u64{
    if i==FOG&&mask!=0{assert_eq!(mask,12);5}else{u64::from(mask.count_ones().max(1))}
}
fn phase_mass(i:u8,mask:u8,j:u8)->u64{
    if i==FOG&&mask!=0{match j{2=>2,3=>3,_=>unreachable!()}}else{1}
}
fn mist(g:&Game,s:&mut State,m:u8)->u8{
    let y=&mut s.x;
    if m!=0&&y[1]>0{
        let j=(0..g.n).find(|&a|g.cards[a].kind==33).unwrap();
        for _ in 0..3{add(&mut s.r,j)}
    }
    if y[1]==0{y[1]=6}
    if m==1||m==2{y[BOOST]+=1}
    y[PH]=if m==2{3}else{1};
    if m==1{12}else{0}
}
fn hurt_now(y:&mut [u8;KEYS]){if y[WOUNDED]>0{y[WOUNDED]=2}}
