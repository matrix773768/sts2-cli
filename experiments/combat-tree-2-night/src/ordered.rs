//! Optional order-sensitive deal. Only attack / power order affects the
//! current Dual Wield implementation. Two piles remain exchangeable bags.
use crate::*;
pub(crate) const DUAL:u8=214;
const LINE:usize=378;
pub(crate) const LENGTH:usize=383;
fn relevant(c:Card)->bool{
    c.hit!=0 || persistent(c.kind)
}
fn read_line(s:&State)->u64{
    let mut b=[0;8];b[..5].copy_from_slice(&s.x[LINE..LENGTH]);u64::from_le_bytes(b)
}
fn write_line(s:&mut State,b:u64,n:u8){
    assert!(n<=10);
    s.x[LINE..LENGTH].copy_from_slice(&b.to_le_bytes()[..5]);
    s.x[LENGTH]=1+n
}
fn append(s:&mut State,j:usize){
    let n=s.x[LENGTH]-1;
    write_line(s,read_line(s)|((j as u64)<<(4*n)),n+1)
}
fn eligible(g:&Game,h:Bag)->Bag{
    let mut t=0;
    for i in 0..g.n{if relevant(g.cards[i]){t+=one(i)*u128::from(count(h,i))}}
    t
}
pub(crate) fn copy_first(s:&mut State,times:u8){
    assert!(s.x[LENGTH]>0);
    if s.x[LENGTH]==1{return}
    let k=(read_line(s)&15) as usize;
    assert!(count(s.h,k)>0);
    for _ in 0..times{
        if size(s.h)<10{add(&mut s.h,k)}else{add(&mut s.r,k)}
        if has_strike(*s,k){s.x[COPIED_STRIKES]+=1}
    }
}
/// For identical, unmodified copies in a menu choose the physically first
/// instance. Keep later copies in their own places. Additions go at right.
pub(crate) fn refresh(g:&Game,s:&State,t:&mut State){
    let mut q=read_line(s);
    let mut want=eligible(g,t.h);
    let mut left=eligible(g,s.h);
    let mut b=0;let mut n=0;
    for _ in 1..s.x[LENGTH]{
        let j=(q&15) as usize;q>>=4;
        if count(left,j)<=count(want,j){
            b|=(j as u64)<<(4*n); n+=1;take(&mut want,j)
        }
        take(&mut left,j)
    }
    assert_eq!(left,0);
    write_line(t,b,n);
    while want!=0{let j=want.trailing_zeros() as usize/8;append(t,j);take(&mut want,j)}
}
const FACT:[u64;11]=[1,1,2,6,24,120,720,5040,40320,362880,3628800];
/// Inspecting two exchangeable portions of the deal separately is essential
/// on reshuffle. Each unique visible order has its product of factorials.
fn layouts(state:State,first:Bag,second:Bag,reverse:bool,w:u64,out:&mut Mass){
    if first==0{
        if second==0{out.push((state,w))}
        else{layouts(state,second,0,reverse,w,out)}
        return
    }
    let mut todo=first;
    while todo!=0{
        let j=if reverse{15-todo.leading_zeros() as usize/8}else{todo.trailing_zeros() as usize/8};
        todo &= !(255*one(j));
        let mut z=state;append(&mut z,j);
        layouts(z,first-one(j),second,reverse,w*count(first,j) as u64,out)
    }
}
pub(crate) fn visible_deal(g:&Game,start:State,s:State,n:u8,x:State,w:u64,reverse:bool,out:&mut Mass){
    let mut top=start;
    let mut base=x;
    for _ in 0..size(s.h)-size(start.h){
        let j=top.x[TOP] as usize-1;
        if relevant(g.cards[j]){append(&mut base,j)}
        pop_top(&mut top)
    }
    let prefix=if size(s.b)<n{s.b}else{0};
    let a=eligible(g,prefix);
    let b=eligible(g,x.h-s.h-prefix);
    let scale=FACT[n as usize]/FACT[size(a) as usize]/FACT[size(b) as usize];
    layouts(base,a,b,reverse,scale*w,out)
}
pub(crate) fn order_den(n:u8)->u64{FACT[n as usize]}
#[cfg(test)]
mod tests{
    use super::*;
    fn toy()->(Game,State){
        let mut g=Game::default();g.n=4;
        g.cards[0].hit=6;g.cards[1].hit=7;g.cards[2].block=5;g.cards[3].kind=DUAL;
        let mut s=State::default();s.x[LENGTH]=1;s.x[0]=32;
        (g,s)
    }
    #[test]
    fn permutations(){
        let (g,mut s)=toy();s.b=2*one(0)+one(1)+one(2);
        let mut m=Move::new(s);m.draw=3;
        let (d,opts)=branches(&g,m,false);
        assert_eq!(d,24);
        let mass=|p|opts.iter().filter(|(z,_)|read_line(z)==p && z.x[LENGTH]==3).map(|x|x.1).sum::<u64>();
        assert_eq!(mass(0x10),6);assert_eq!(mass(0x01),6);assert_eq!(mass(0),6);
        assert_eq!(opts.len(),6);
    }
    #[test]
    fn known_top_and_reshuffle(){
        let(g,mut s)=toy();s.b=one(0)+one(1);s.r=one(1)+one(2);s.x[TOP]=2;
        let mut m=Move::new(s);m.draw=4;
        let (d,mut opts)=branches(&g,m,false);
        assert_eq!(opts.len(),1);
        let (mut z,w)=opts.pop().unwrap();assert_eq!(w,d);assert_eq!(read_line(&z),0x101);
        let y=z; take(&mut z.h,1);refresh(&g,&y,&mut z);
        assert_eq!(read_line(&z),0x10);
        copy_first(&mut z,2);assert_eq!(count(z.h,0),3);
    }
}
