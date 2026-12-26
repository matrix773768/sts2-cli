// Ethereal acquired during combat is local to the selected instance. A
// repeated class needs separate counts in all three piles. A singleton
// needs only a mark and cannot collide with another card during a shuffle.
const CLASH:u8=57;
const DAGGER:u8=58;
const EPIC:u8=59;
const SCULPT:u8=60;
const GHOST_STRIKE:u8=61;
const GHOST_DEFEND:u8=62;
const GHOST_ANGER:u8=63;
const CANNON:usize=116;
const GHOST:usize=117;
const SELECT_GHOST:u8=15;
fn ghosted(c:Card,s:State,j:usize)->bool{
    ethereal(c)||matches!(c.kind,61..=63)||(s.x[GHOST+j/8]&(1<<(j%8)))!=0
}
fn mark_ethereal(g:&Game,s:&mut State,j:usize){
    assert!(count(s.h,j)>0&&!ghosted(g.cards[j],*s,j));
    let c=g.cards[j];
    let kind=match c.kind{0=>GHOST_STRIKE,1=>GHOST_DEFEND,14=>GHOST_ANGER,_=>0};
    if kind!=0{
        let alt=(0..g.n).find(|&i|g.cards[i].kind==kind&&g.cards[i].up==c.up).unwrap();
        take(&mut s.h,j);add(&mut s.h,alt)
    }else{
        assert_eq!(count(s.h,j)+count(s.r,j)+count(s.b,j),1);
        s.x[GHOST+j/8]|=1<<(j%8);
    }
    if s.x[CHOICE]!=0{
        s.x[CHOICE]=0;
        add(&mut s.r,s.x[WAIT]as usize-1);s.x[WAIT]=0
    }
}
fn sculpt(g:&Game,z:&mut State,k:usize){
    let mut cnt=0;let mut pick=0;
    for j in 0..g.n{
        if count(z.h,j)>0&&!ghosted(g.cards[j],*z,j){
            pick=j;cnt+=count(z.h,j);
        }
    }
    if cnt>1{z.x[WAIT]=1+k as u8;z.x[CHOICE]=SELECT_GHOST}
    if cnt==1{mark_ethereal(g,z,pick)}
}
