// Exact variable-width storage for OP4 values. A zero length means zero,
// an empty second/third field encodes an exact value only when flagged.
#[derive(Default)]
struct Cache {
    index:HashMap<(u8,G,B),u64>,
    chunks:Vec<Vec<u64>>
}
const BLOCK:usize=1<<18;
impl Cache{
    fn len(&self)->usize{self.index.len()}
    fn fetch(&self,k:&(u8,G,B))->Option<V>{self.index.get(k).map(|n|self.load(*n))}
    #[inline(always)]
    fn load(&self,code:u64)->V{
        let index=(code>>16)as usize;
        let row=&self.chunks[index/BLOCK];
        let mut pos=index%BLOCK;
        let mut one=|shift:usize|{
            let n=((code>>shift)&31)as usize;
            let mut x=ZERO;
            x.0[..n].copy_from_slice(&row[pos..pos+n]);pos+=n;
            x
        };
        let l=one(0);
        if code&32768!=0{V{l,u:l,m:ZERO}}else{V{l,u:one(5),m:one(10)}}
    }
    fn insert(&mut self,key:(u8,G,B),value:V){
        if self.chunks.last().map_or(true,|v|v.len()+3*N>BLOCK){
            self.chunks.push(Vec::with_capacity(BLOCK))
        }
        let start=(self.chunks.len()-1)*BLOCK;
        let row=self.chunks.last_mut().unwrap();
        let mut code=((start+row.len())as u64)<<16;
        let mut put=|x:U,shift:usize|{
            let n=x.0.iter().rposition(|&w|w!=0).map_or(0,|q|q+1);
            row.extend_from_slice(&x.0[..n]);code|=(n as u64)<<shift;
        };
        put(value.l,0);
        if value.l==value.u && value.m==ZERO{code|=32768}
        else{put(value.u,5);put(value.m,10)}
        let test=self.load(code);
        assert!(test.l==value.l&&test.u==value.u&&test.m==value.m);
        assert!(self.index.insert(key,code).is_none());
    }
}
