// Physical copies of a kind are exchangeable. A known card is included in b.
// a contains every recyclable card across all zones, including current hand.
const K:usize=21;
type Bag=u128;
fn one(j:usize)->Bag {1<<(6*j)}
fn n(b:Bag,j:usize)->u8 {((b>>(6*j))&63) as u8}
fn size(b:Bag)->u8 {(0..K).map(|j|n(b,j)).sum()}
fn sub(b:Bag,h:Bag)->Bag {debug_assert!((0..K).all(|j|n(b,j)>=n(h,j))); b-h}
fn bits(mut x:u64)->Bag {
    let mut b=0;
    while x>0 {b+=one((x&31)as usize-1);x>>=5}
    b
}
fn choose(a:u8,b:u8)->u64 {
    if b>a{return 0}
    (1..=b.min(a-b)).fold(1u64,|s,k|s*((a+1-k)as u64)/k as u64)
}
#[derive(Clone,Copy,Hash,PartialEq,Eq,Debug,Default,PartialOrd,Ord)]
struct Stock{a:Bag,b:Bag,top:u64,bot:u64}
impl Stock{
    fn mix(self)->Self{Stock{b:self.a,top:0,bot:0,..self}}
    fn pin(&mut self,j:usize){assert!(self.top>>55==0); self.top=(self.top<<5)|(j as u64+1);self.b+=one(j)}
}
fn combinations(out:&mut Vec<(Bag,Stock,f64)>,z:Stock,h:Bag,j:usize,left:u8,w:u64,d:u64) {
    if left==0 {out.push((h,z,w as f64/d as f64));return}
    if j==K{return}
    let count=n(z.b,j);
    for m in 0..=left.min(count){
        let k=one(j)*m as u128;
        combinations(out,Stock{b:z.b-k,..z},h+k,j+1,left-m,w*choose(count,m),d)
    }
}
type Deal=Rc<Vec<(Bag,Stock,f64)>>;
impl Engine {
    fn recycled(&self,h:Bag)->Bag{h&!self.vanish}
    fn deal(&mut self,mut z:Stock,mut left:u8,samples:u16)->Deal{
        let key=(z,left,samples);
        if let Some(k)=self.hands.get(&key){return k.clone()}
        let mut h=0;
        // Known prefix, unknown middle, ordered bottom. Refill at most once.
        let mut refill=true;
        loop{
            if left==0{break}
            if z.top!=0{
                let k=one((z.top&31)as usize-1);
                h+=k; z.b-=k;z.top>>=5;left-=1;continue
            }
            let m=z.b-bits(z.bot);
            if size(m)>left{break}
            left-=size(m);h+=m;z.b-=m;
            if left==0{break}
            if z.bot!=0{z.top=z.bot;z.bot=0;continue}
            if !refill{break}
            z.b=sub(z.a,self.recycled(h));refill=false;
        }
        let mut v=Vec::new();
        if left==0||z.b==0{v.push((h,z,1.))}
        else{
            let pool=z.b-bits(z.bot);let total=size(pool);
            let count=choose(total,left);
            assert!(count>0);
            if samples==0||count<=samples as u64{
                combinations(&mut v,Stock{b:pool,..z},h,0,left,1,count);
                for (_,r,_)in &mut v{r.b+=bits(z.bot)}
            }else{
                // Quantile strata over physical combinations, same shift for all alternatives.
                for t in 0..samples{
                    let mut u=((t as u128*65536+self.shift as u128)*count as u128/(65536*samples as u128))as u64;
                    let mut b=pool;let mut m=total;let mut d=left;let mut taken=0;
                    for j in 0..K{for _ in 0..n(pool,j){
                        if d==0{break}
                        let c=choose(m-1,d-1);
                        if u<c{taken+=one(j);b-=one(j);d-=1}else{u-=c}
                        m-=1;
                    }}
                    assert_eq!(d,0);
                    v.push((h+taken,Stock{b:b+bits(z.bot),..z},1./samples as f64));
                }
            }
        }
        assert!(!v.is_empty() && (v.iter().map(|t|t.2).sum::<f64>()-1.).abs()<1e-9);
        let d=Rc::new(v);self.hands.insert(key,d.clone());d
    }
}
