// All states keep their concrete hand, bag, discard, and effect bytes.
// Different values may share a table position only after exact integer equality.
// No lossy lookup or cache eviction, no assumed quotient identity.
type Wire=[u8;64];
fn concrete_record(k:&Key)->Wire{
    let (s,t,r)=*k;
    assert_eq!(KEYS,80);
    let mut v=[0u8;64];v[0]=t;v[1]=r;
    let mut end=18;
    for (i,b) in s.h.to_le_bytes().into_iter().chain(s.b.to_le_bytes()).chain(s.r.to_le_bytes()).chain(s.x).enumerate(){
        if b==0{continue}
        v[2+i/8]|=1<<(i%8);v[end]=b;end+=1
    }
    v
}
struct LargeReader{
    records:Vec<HashMap<Wire,u32>>,values:Vec<U>,indices:HashMap<U,u32>,n:usize
}
impl LargeReader{
    fn new()->Self{Self{records:(0..256).map(|_|HashMap::default()).collect(),values:vec![],indices:HashMap::default(),n:0}}
    fn shard(v:&Wire)->usize{
        use std::hash::{Hash,Hasher};
        let mut h=Fold::default();v.hash(&mut h);(h.finish()>>56)as usize
    }
    fn len(&self)->usize{self.n}
    fn get(&self,k:&Key)->Option<&U>{
        let v=concrete_record(k);
        let &id=self.records[Self::shard(&v)].get(&v)?;
        Some(&self.values[id as usize])
    }
    fn insert(&mut self,k:Key,z:U){
        let v=concrete_record(&k);
        let id=if let Some(&j)=self.indices.get(&z){j}else{
            let j=self.values.len()as u32;self.values.push(z);self.indices.insert(z,j);j
        };
        assert!(self.records[Self::shard(&v)].insert(v,id).is_none());self.n+=1
    }
}
