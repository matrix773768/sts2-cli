// Output convention 1: unbounded payment. Convention 2: actual-life payment
// and death risk of the same continuation. Sorting penalty is outside the net.
use crate::facts5::{D,VERSION,Facts};
const W:usize=48;
const M:usize=32;
#[derive(Clone)]
pub struct Reader5{
    pub mode:u32,embed:Vec<[f32;W]>,bias:[f32;W],
    a:[[f32;M];W],u:[f32;M],b:[[f32;3];M],v:[f32;3]
}
fn soft(y:f32)->f32{if y>20.{y}else{y.exp().ln_1p()}}
impl Reader5{
    pub fn open(path:&str)->Self{
        let bytes=std::fs::read(path).unwrap();
        assert_eq!(&bytes[..8],b"N5PAID01");
        let mut it=bytes[8..].chunks_exact(4).map(|b|u32::from_le_bytes(b.try_into().unwrap()));
        assert_eq!(it.next().unwrap(),VERSION,"invalid feature version");
        let mode=it.next().unwrap();assert!(mode<=2);
        for m in [D,W,M]{assert_eq!(it.next().unwrap(),m as u32)}
        let mut next=||{let x=f32::from_bits(it.next().unwrap());assert!(x.is_finite());x};
        assert_eq!([next(),next()],[8.,24.]);
        let model=Self{mode,embed:(0..D).map(|_|std::array::from_fn(|_|next())).collect(),
            bias:std::array::from_fn(|_|next()),
            a:std::array::from_fn(|_|std::array::from_fn(|_|next())),u:std::array::from_fn(|_|next()),
            b:std::array::from_fn(|_|std::array::from_fn(|_|next())),v:std::array::from_fn(|_|next())};
        assert!(it.next().is_none() && bytes.len()%4==0);model
    }
    pub fn predict(&self,z:&Facts,finite:bool,mask:bool)->(f32,f32){
        assert!(!z.rows.is_empty());
        let mut x=self.bias;
        let no_id=mask||self.mode==2;
        for &(key,v) in &z.rows{
            let i=(key&65535)as usize;
            if (self.mode==0 && i>=32768)||(no_id && (i&16384)!=0){continue}
            let q=&self.embed[i];
            for j in 0..W{x[j]+=q[j]*v}
        }
        let mut h=self.u;
        for (i,y)in x.into_iter().enumerate(){
            if y>0.{for j in 0..M{h[j]+=y*self.a[i][j]}}
        }
        let mut a=self.v;
        for(i,y)in h.into_iter().enumerate(){
            if y>0.{for j in 0..3{a[j]+=y*self.b[i][j]}}
        }
        if finite{(24.*soft(a[1]),1./(1.+(-a[2]).exp()))}else{(8.*soft(a[0]),0.)}
    }
}
pub fn read_frames(model:&Reader5,path:&str,masked:bool){
    let data=std::fs::read(path).unwrap();
    let mut it=data.chunks_exact(4).map(|x|u32::from_le_bytes(x.try_into().unwrap()));
    let mut dt=0u128;let mut n=0u64;
    let mut cold=String::new();
    while let Some(m)=it.next(){
        let mut z=Facts::default();let mut finite=false;
        for _ in 0..3{it.next().unwrap();}
        if m==0{cold.push_str("0 0\n");continue}
        for _ in 0..m{
            let k=it.next().unwrap();let x=f32::from_bits(it.next().unwrap());
            if k==1{finite=true}z.value(k,x)
        }
        let t=std::time::Instant::now();
        let (p,r)=model.predict(&z,finite,masked);
        dt+=t.elapsed().as_nanos();n+=1;
        cold.push_str(&format!("{p} {r}\n"));
    }
    print!("{cold}");println!("Z {n} {dt}")
}
