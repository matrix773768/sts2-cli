// Exact pre-reveal cache. Variable payload with a fixed 26-byte bit map for
// the 3x16 pile counts and up to 160 state bytes. Preserve all nonzero bytes in
// natural order. No fingerprint is used for equality. Oversize records miss.
type Small=[u8;80];
fn record(k:&BeforeKey)->Option<Small>{
    let (s,t,r,n,intents,after,turn)=*k;
    let mut v=[0u8;80];v[..6].copy_from_slice(&[t,r,n,intents,after.try_into().unwrap(),turn as u8]);
    let mut at=32;
    for (j,b) in s.h.to_le_bytes().into_iter().chain(s.b.to_le_bytes()).chain(s.r.to_le_bytes()).chain(s.x).enumerate(){
        if b==0{continue}
        if at==80{return None}
        v[6+j/8]|=1<<(j%8);v[at]=b;at+=1
    }
    Some(v)
}
const SHARDS:usize=64;
fn part<T:std::hash::Hash>(k:&T)->usize{
    use std::hash::Hasher;
    let mut h=Fold::default();k.hash(&mut h);
    (h.finish()>>58)as usize
}
struct Economy{
    chunks:Vec<HashMap<Small,(u32,u32)>>,
    ids:HashMap<U,u32>,codes:Vec<U>,capacity:usize,
}
impl Economy{
    fn new(cap:usize)->Self{
        assert!(KEYS<=160);
        Self{chunks:(0..SHARDS).map(|_|HashMap::default()).collect(),ids:HashMap::default(),codes:vec![],capacity:cap}
    }
    fn get(&self,k:&Option<Small>)->Option<Bounds>{
        let p=k.as_ref()?;
        let &(a,b)=self.chunks[part(p)].get(p)?;
        Some(Bounds{lo:self.codes[a as usize],up:self.codes[b as usize]})
    }
    fn code(&mut self,u:U)->u32{
        if let Some(&i)=self.ids.get(&u){return i}
        let i=self.codes.len()as u32;
        self.codes.push(u);self.ids.insert(u,i);i
    }
    fn insert(&mut self,k:Option<Small>,v:Bounds){
        if let Some(k)=k{
            if self.codes.len()>9000000/N{return}
            let pair=(self.code(v.lo),self.code(v.up));
            let block=&mut self.chunks[part(&k)];
            if block.len()>=self.capacity/SHARDS{block.clear()}
            block.insert(k,pair);
        }
    }
    fn len(&self)->usize{self.chunks.iter().map(|c|c.len()).sum()}
}
// Full-state reverse verifier. Different encoding, independent state count,
// no interning. Distinct eviction policy. Keep deeper entries preferentially.
struct Slices{
    chunks:Vec<HashMap<BeforeKey,U>>,limit:usize
}
impl Slices{
    fn new(cap:usize)->Self{
        let limit=cap.min(match N{8=>3520000,16=>3300000,_=>1750000})/SHARDS;
        Self{chunks:(0..SHARDS).map(|_|HashMap::default()).collect(),limit}
    }
    fn get(&self,k:&BeforeKey)->Option<&U>{self.chunks[part(k)].get(k)}
    fn insert(&mut self,k:BeforeKey,v:U){
        let block=&mut self.chunks[part(&k)];
        if block.len()>=self.limit{
            block.retain(|key,_|key.1>1);
            if block.len()*8>7*self.limit{block.clear()}
        }
        block.insert(k,v);
    }
    fn len(&self)->usize{self.chunks.iter().map(|c|c.len()).sum()}
}
