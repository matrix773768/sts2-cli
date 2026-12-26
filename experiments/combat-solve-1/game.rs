// Only the two validated encounters, unupgraded R/RB, no other modifiers.
// The encounter and deck never vary in one engine. The public key omits
// only constants. Shields are either 0 or 6. At most 16 more turns.
#[inline(always)]
fn token(g:G)->u64{
    debug_assert!(g.s<64 && g.v[0]<64 && g.v[1]<64 && g.h[0]<128 && g.h[1]<128);
    let x=g.h[0]as u64 | (g.h[1]as u64)<<7 | (g.v[0]as u64)<<14 | (g.v[1]as u64)<<20;
    x | (g.w as u64)<<26 | (g.m as u64)<<27 | (g.s as u64)<<29 |
        ((g.q[0]>0)as u64)<<35 | ((g.q[1]>0)as u64)<<36
}
#[inline(always)]
fn bag(b:B)->usize{
    b[0]as usize+6*(b[1]as usize+5*(b[2]as usize+2*(b[3]as usize+2*(b[7]as usize+2*b[8]as usize))))
}
#[derive(Clone,Copy,Default,Debug)]
struct Move{g:G,c:u8,p:u32}
impl Move{
    #[inline(always)]fn hp(self)->u8{self.g.h[0]+self.g.h[1]}
    #[inline(always)]fn dominates(self,a:Self)->bool{
        self.c<=a.c && self.g.w<=a.g.w && (0..2).all(|j|self.g.h[j]==0 ||
            self.g.h[j]<=a.g.h[j] && self.g.v[j]>=a.g.v[j])
    }
}
// Ordering of paths uses the attached pilot's digits. Stop at death,
// end of turn or the first reveal. The latter is added outside dominance.
fn emit(program:&Program,out:&mut Vec<Move>,g:G,h:B,e:u8,d:u8,blood:u8,p:u32){
    let dead=g.h==[0,0];
    let (y,c)=if dead{(g,0)}else{advance(g,d)};
    let x=Move{g:y,c:blood+c,p:if dead{p}else{10*p+8}};
    if !out.iter().any(|v|v.dominates(x)){
        out.retain(|v|!x.dominates(*v));
        out.push(x)
    }
    if dead{return}
    if h[1]>0 && e>0{
        let mut r=h;r[1]-=1;
        emit(program,out,g,r,e-1,d+5,blood,p*10+3)
    }
    if p%10==3{return}
    if h[8]!=0 && p==0{
        let mut r=h;r[8]-=1;
        emit(program,out,g,r,e+2,d,3,6)
    }
    for k in [0,2]{
        let slot=program.slots[k];
        if h[k]==0||e<slot.op.fee{continue}
        let mut r=h;r[k]-=1;
        for j in 0..2{
            if g.h[j]==0{continue}
            let (y,f,b,_)=Program::apply(g,e,d,slot,j);
            emit(program,out,y,r,f,b,blood,10*p+(if k==0{1}else{4})+j as u32)
        }
    }
}
fn menu(program:&Program,g:G,h:B,e:u8,d:u8)->Rc<Vec<Move>>{
    let mut list=Vec::with_capacity(5);
    emit(program,&mut list,g,h,e,d,0,0);
    list.sort_unstable_by_key(|x|(x.c,x.hp(),x.p));
    assert!(!list.is_empty()&&list.len()<32);
    Rc::new(list)
}
fn sample_hands(full:&Hands,n:usize,offset:u64)->Hands{
    if n==0||full.1.len()<=n{return full.clone()}
    let mut z=Vec::new();let mut pos=0;
    for &(h,b,w)in &full.1{
        let mut count=0;
        for k in 0..n as u64{
            let rank=(100*k+offset)*full.0/(100*n as u64);
            count+=u64::from(pos<=rank&&rank<pos+w);
        }
        if count>0{z.push((h,b,count))}
        pos+=w;
    }
    assert_eq!(z.iter().map(|x|x.2).sum::<u64>(),n as u64);
    (n as u64,z)
}
fn fixed(m:&[Move],width:usize)->u32{
    if width==0||width>=m.len(){return (1<<m.len())-1}
    let attack=m.iter().enumerate().min_by_key(|v|v.1.hp()).unwrap().0;
    let mut keep:u32=1|(1<<attack.max(1));
    for i in 1..m.len(){if keep.count_ones()as usize>=width{break}keep|=1<<i}
    keep
}
