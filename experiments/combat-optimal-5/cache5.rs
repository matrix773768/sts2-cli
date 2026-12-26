// Replaceable direct-mapped transpositions. The mixer only selects a slot.
// A hit requires full equality of all public fields, depth and draw credit.
struct Buckets{
    slots:Vec<Option<Box<(Key,Bounds,u8)>>>,
    hits:u64,
}
impl Buckets{
    fn new()->Self{Self{slots:(0..1usize<<CACHE_LOG).map(|_|None).collect(),hits:0}}
    fn address(k:&Key)->usize{
        use std::hash::{Hash,Hasher};
        let mut h=Fold::default();k.hash(&mut h);
        (h.finish()>>(64-CACHE_LOG))as usize
    }
    fn get(&mut self,i:usize,k:&Key)->Option<(Bounds,u8)>{
        if let Some(x)=&self.slots[i]{
            if x.0==*k{self.hits+=1;return Some((x.1,x.2))}
        }
        None
    }
    fn put(&mut self,i:usize,k:Key,v:Bounds,a:u8){
        if let Some(x)=&mut self.slots[i]{**x=(k,v,a)}
        else{self.slots[i]=Some(Box::new((k,v,a)))}
    }
}
