// Alternative legal-requirement filters for OPTIMAL-4. Input order is never changed.
fn pack(b:B)->u64{b.iter().rev().fold(0u64,|x,&v|(x<<4)+v as u64)}
const GUARD:u64=0x8888888888;
#[derive(Default)]
struct Index{
 rows:Vec<Out>,words:Vec<u64>,deny:Vec<[[u64;4];10]>,mode:u8
}
impl Index{
 fn new(rows:Vec<Out>,mode:u8)->Self{
   let mut r=Index{rows,mode,..Default::default()};
   if mode==3{r.words=r.rows.iter().map(|o|pack(o.need)).collect()}
   if mode==5{
      r.deny=vec![[[0;4];10];r.rows.len().div_ceil(64)];
      for (j,o)in r.rows.iter().enumerate(){
          for k in 0..10{
             assert!(o.need[k]<=3);
             for c in 0..o.need[k]as usize{r.deny[j/64][k][c]|=1u64<<(j%64)}
          }
      }
   }
   r
 }
 fn filtered(&self,h:B)->Filter<'_>{
    Filter{p:self,h,pack:if self.mode==3{GUARD+pack(h)}else{0},at:0,bits:0}
 }
}
struct Filter<'a>{p:&'a Index,h:B,pack:u64,at:usize,bits:u64}
impl<'a> Iterator for Filter<'a>{
 type Item=&'a Out;
 #[inline(always)]
 fn next(&mut self)->Option<Self::Item>{
   if self.p.mode==5{
      while self.bits==0{
         if self.at>=self.p.deny.len(){return None}
         let row=&self.p.deny[self.at];
         let mut rejected=0u64;
         for j in 0..10{rejected|=row[j][self.h[j].min(3)as usize]}
         self.bits=!rejected;self.at+=1;
      }
      let j=(self.at-1)*64+self.bits.trailing_zeros()as usize;
      self.bits&=self.bits-1;return self.p.rows.get(j)
   }
   while self.at<self.p.rows.len(){
      let i=self.at;self.at+=1;
      let y=&self.p.rows[i];
      if self.p.mode==3{if (self.pack-self.p.words[i])&GUARD==GUARD{return Some(y)}}
      else if (0..10).all(|j|y.need[j]<=self.h[j]){return Some(y)}
   }
   None
 }
}
type Menu=Rc<Index>;
