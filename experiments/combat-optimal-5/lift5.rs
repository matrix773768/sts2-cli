// Evaluate a compact policy on the *full* action model. No rules, draw
// classes or legal menus are replaced on the full side. Only the lookup
// of a policy choice uses the projection. Optionally retain every concrete
// observation instead of using the public quotient as the transposition key.
struct Compact {
    lookup:Vec<usize>,inverse:Vec<usize>,mask:[u8;2],pot:bool,concrete:bool
}
impl Compact {
    fn parse(x:&mut Tokens,n:usize)->Self{
        let pot=num::<u8>(x)>0;
        let concrete=num::<u8>(x)>0;
        let mask=[num(x),num(x)];
        let lookup:Vec<usize>=(0..n).map(|_|num(x)).collect();
        let mut inverse=vec![usize::MAX;n];
        for (j,&v) in lookup.iter().enumerate(){inverse[v]=j}
        Self{pot,concrete,mask,lookup,inverse}
    }
    fn obs(&self,mut s:State)->State{
        let squash=|v|self.lookup.iter().enumerate().map(|(i,&j)|one(j)*count(v,i)as u128).sum();
        s.b=squash(s.b);s.r=squash(s.r);s.h=squash(s.h);
        s.x[STRIKE_MASK..STRIKE_MASK+2].copy_from_slice(&self.mask);
        if !self.pot{s.x[POT]=0}
        s.x[STOMP]=0;
        for k in [TOP,CHOICE,WAIT,CHEAP,FORK,TAIL,TAIL+1,TAIL+2,TAIL+3,STAMPEDE]{assert_eq!(s.x[k],0)}
        s
    }
    fn lift(&self,a:u8)->u8{
        if a==0||a>=82{return a}
        assert!(a<=64);
        1+4*self.inverse[(a as usize-1)/4]as u8+(a-1)%4
    }
}
