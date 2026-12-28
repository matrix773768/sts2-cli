// H ABI. Per-pile fields. Static class widths are verified at build.
// A live pile stores no padding metadata or hidden order.
pub type Bag=u128;
pub const TYPES:usize=47;
pub const WIDTH:[u8;TYPES]=[/* WIDTH */];
pub const POS:[u8;TYPES]=[/* POS */];
const ACCESS:[usize;128]=[/* ACCESS */];
#[inline] pub fn first_h(b:Bag)->usize{ACCESS[b.trailing_zeros()as usize]}
#[inline] pub fn one(k:usize)->Bag{1u128<<POS[k]}
#[inline] pub fn max_h(k:usize)->u8{(1u8<<WIDTH[k])-1}
#[inline] pub fn mask_h(k:usize)->Bag{one(k)*max_h(k)as u128}
#[inline] pub fn count(b:Bag,k:usize)->u8{((b>>POS[k])as u8)&max_h(k)}
pub(crate) fn size(mut b:Bag)->u8{
    let mut sum=0;
    while b!=0{let k=first_h(b);sum+=count(b,k);b&=!mask_h(k)}
    sum
}
pub(crate) fn take(b:&mut Bag,k:usize){
    assert!(count(*b,k)>0);*b-=one(k)
}
pub(crate) fn add(b:&mut Bag,k:usize){
    assert!(count(*b,k)<max_h(k),"full field {k}");*b+=one(k)
}
pub fn h_play(j:usize,t:u8)->u8{
    if j<16{1+4*j as u8+t}else if j<29{65+4*j as u8+t}else{assert_eq!(t,0);152+j as u8}
}
pub fn h_slot(a:u8)->usize{
    if a<65{(a as usize-1)/4}else if a<181{(a as usize-65)/4}else{a as usize-152}
}
pub(crate) fn h_cut(k:usize,x:&[u8;KEYS])->u8{
    match k{31..=44=>1,45|46=>2,0..=15=>x[MARK+k],_=>0}
}
pub(crate) fn new_fee(k:usize)->usize{
    match k{0..=13=>31+k,33=>45,37=>46,_=>k}
}
pub(crate) fn allow_cut(s:&State)->bool{
    for i in 0..14{
        let from=31+i;
        let remain=if i==2||i==6{0}else{count(s.h,from)};
        let n=remain+count(s.h,i)+count(s.r,from)+count(s.b,from);
        if n>max_h(from){return false}
        if i==2||i==6{
            let j=new_fee(from);
            if count(s.h,from)+count(s.h,j)+count(s.r,j)+count(s.b,j)>max_h(j){return false}
        }
    }
    true
}
pub(crate) fn h_discount(g:&Game,s:&mut State){
    assert!(g.n==47 && allow_cut(s));
    let old=s.h;
    // Higher source before lower, each physical card moves exactly once.
    for j in (0..47).rev(){
        let qty=count(old,j);
        if qty==0{continue}
        if j==14||j==15{
            s.x[MARK+j]=(s.x[MARK+j]+1).min(g.cards[j].energy);
        }else{
            let k=new_fee(j);
            if k==j{continue}
            for _ in 0..qty{take(&mut s.h,j);add(&mut s.h,k)}
        }
    }
}
pub const HELLO:usize=372;
pub const WELCOME:u8=251;
pub const COMMON:[u8;20]=[67,30,42,19,5,29,13,6,26,43,23,12,14,98,79,32,40,7,41,84];
pub(crate) fn seeded(g:&Game)->bool{
    matches!((g.n,g.enemy),(28|29,127)|(47,123|203))
    && !g.razor && g.cards[26].kind==WELCOME
    && COMMON.iter().zip((0..12).chain(16..24)).all(|(&id,j)|g.cards[j].kind==id && g.cards[j].up==0)
}
