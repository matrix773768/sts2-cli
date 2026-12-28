// Compact index, not an equivalence key. Hash digits intentionally use
// only the high-variance coordinates. EVERY hit compares all state bytes.
// Open addressing with no deletions; all states belong to just one root.
#[derive(Default)]
struct Slab2{ slots:Vec<u64>,collisions:u64 }
fn filter_hash(s:&State)->u64{
    let mut h=0xd6e8feb86659fd93u64;
    macro_rules! mix{($n:expr)=>{h=(h.rotate_left(21)^($n as u64)).wrapping_mul(0xa24baed4963ee407)}}
    mix!(s.h);mix!(s.h>>64);mix!(s.b);mix!(s.b>>64);mix!(s.r);mix!(s.r>>64);
    for k in [0,8,16,24,32,56,64,112,120,152,232,280,376]{
        mix!(u64::from_le_bytes(s.x[k..k+8].try_into().unwrap()));
    }
    h^(h>>32)
}
impl Slab2{
    fn find(&mut self,s:&State,states:&[Public2])->Result<usize,(usize,u64)>{
        const MASK:u64=(1<<22)-1;
        if states.len()*8>=self.slots.len()*5{
            let n=(self.slots.len()*2).max(256);
            assert!(n<=1<<20);
            let mut slots=vec![0;n];
            for &x in &self.slots{
                if x==0{continue}
                let mut k=(x>>22)as usize&(n-1);
                while slots[k]!=0{k=(k+1)&(n-1)}
                slots[k]=x
            }
            self.slots=slots
        }
        let h=filter_hash(s)<<22;
        let n=self.slots.len();
        let mut j=(h>>22)as usize&(n-1);
        loop{
            let slot=self.slots[j];
            if slot==0{return Err((j,h))}
            if slot&!MASK==h{
                let id=(slot&MASK)as usize-1;
                if &states[id].s==s{return Ok(id)}
                self.collisions+=1;
            }
            j=(j+1)&(n-1);
        }
    }
}
// A fresh epoch for each wave and a separate per-law destination. This
// removes two tiny lookups per term without changing summation order.
#[inline]
fn fuse(v:&mut Vec<Outcome>,stamp:&mut u64,epoch:u64,o:Outcome){
    if *stamp>>32==epoch{
        let y=&mut v[*stamp as u32 as usize];
        debug_assert_eq!(y.id,o.id);
        y.p+=o.p;y.t.fold(o.t,o.p/y.p)
    }else{
        *stamp=(epoch<<32)|v.len()as u64;v.push(o)
    }
}

impl Slab2{
    fn probe(&self,s:&State,states:&[Public2])->Option<usize>{
        const MASK:u64=(1<<22)-1;
        let h=filter_hash(s)<<22;
        let n=self.slots.len();
        let mut j=(h>>22)as usize&(n-1);
        while self.slots[j]!=0{
            let slot=self.slots[j];
            let id=(slot&MASK)as usize-1;
            if slot&!MASK==h && &states[id].s==s{return Some(id)}
            j=(j+1)&(n-1);
        }
        None
    }
}
