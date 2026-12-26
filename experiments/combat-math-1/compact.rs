// Positive-cost, fixed dictionary lowering. Nothing here accepts a master or deck ID.
#[derive(Copy,Clone,Debug,Default)]
struct Out { g:G,c:u8,word:u32,need:B,reveal:bool,e:u8,d:u8 }
#[derive(Default,Copy,Clone)]
struct Slot { op:Effect, k:usize, code:u32, count:u8 }
#[derive(Default)]
struct Program { slots:[Slot;7], len:usize }
impl Program {
    fn lower(cards:B)->Self {
        let mut p=Self::default();
        // Ordinals are wire actions, not a mapping from particular deck signatures.
        for (k,code,cost,power,block) in [(0,1,1,6,0),(1,5,1,0,5),(2,3,2,8,0),
                (4,7,3,32,0),(5,9,1,5,5),(6,11,1,9,0),(7,13,1,0,8)] {
            if cards[k]==0 {continue}
            p.slots[p.len]=Slot {op:effect(k as u8,0,cost,power,block,false),k,code,count:cards[k]};
            p.len+=1;
        }
        assert_eq!((cards[8],cards[9]),(0,0));
        p
    }
    fn emit(&self,g:G,e:u8,d:u8,prefix:u32,spent:B,out:&mut Vec<Out>) {
        let (next,loss)=advance(g,d);
        out.push(Out{g:next,word:prefix+6,c:loss,need:spent,reveal:false,e:0,d:0});
        if e==0 {return}
        for slot in &self.slots[..self.len] {
            let Slot{op,k,count,code}=*slot;
            if op.fee>e||spent[k]>=count {continue}
            let mut need=spent; need[k]+=1;
            let left=e-op.fee;
            for j in 0..if op.base==0 {1} else {2} {
                let mut z=g;
                if op.base!=0 {
                    if z.h[j]==0 {continue}
                    let n=strike_points(op.base.into(),100,g.v[j]!=0);
                    (z.h[j],z.q[j])=absorb(z.h[j],z.q[j],n);
                    if op.vulnerable>0 {
                        if g.i==0 && g.w!=0 {z.w=0} else {z.v[j]+=op.vulnerable}
                    }
                }
                let word=prefix+code+j as u32;
                #[cfg(meter)] bump(k);
                if z.h==[0,0] {
                    out.push(Out{word,need,g:G::default(),c:0,reveal:false,e:0,d:0})
                } else if op.draw!=0 {
                    out.push(Out{word,need,g:z,c:0,reveal:true,e:left,d:d+op.guard})
                } else {
                    self.emit(z,left,d+op.guard,word<<4,need,out)
                }
            }
        }
    }
}
fn advance(mut g:G,d:u8)->(G,u8) {
    #[cfg(meter)] bump(10);
    let mut incoming=0;
    for j in 0..2 {
        if g.h[j]==0 {g.v[j]=0;continue}
        g.v[j]=g.v[j].saturating_sub(1);
        let (n,hits)=enemy_hit(g.i,g.m,g.s,j);
        let single=if g.i==4&&g.w>0 {n*3/2} else {n};
        incoming+=single*hits
    }
    let roar=g.i==4 && g.m==2;
    (g.m,g.s,g.q,_)=cycle(g.i,g.m,g.s,g.h,g.s!=0);
    if g.i==4 {
        if roar {g.s=1;g.w=3} else {g.w=g.w.saturating_sub(1)}
    }
    (g,incoming.saturating_sub(d))
}
#[inline(always)]
fn fits(h:B,need:B)->bool {
    #[cfg(scalar)] { (0..10).all(|j|h[j]>=need[j]) }
    #[cfg(not(scalar))] {
        // Lanes are <128. Guard bits prevent any borrow across byte boundaries.
        let a=u64::from_le_bytes(h[..8].try_into().unwrap());
        let b=u64::from_le_bytes(need[..8].try_into().unwrap());
        const MSB:u64=0x8080808080808080;
        ((a|MSB)-b)&MSB==MSB && need[8]<=h[8] && need[9]<=h[9]
    }
}
