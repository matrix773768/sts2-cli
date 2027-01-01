// Quantize physical combinations in public effect order. Count first, then
// decide whether even the compressed support exceeds the request allowance.
impl Engine {
    fn shape(&self,j:usize)->(i32,i32,i32,usize){
        let c=self.cards[j];
        let hit=c.hit as i32*c.count as i32;
        let delay=8*c.draw as i32+8*c.pin as i32+6*c.power as i32+4*c.expose as i32;
        let defence=c.block as i32;
        let relevance=if c.cost>self.energy{0}else{hit+defence+delay+(c.area && self.dual)as i32*hit};
        // Tie-breaking uses every supported property before any kind ID.
        (relevance,defence-hit,-(c.cost as i32),self.canonical[j])
    }
    fn proposal(&self,mode:usize)->u16{
        if self.plan[mode]==0 {self.samples} else {self.plan[mode]}
    }
    fn approx(&mut self,out:&mut Vec<(Bag,Stock,f64)>,z:Stock,h:Bag,pool:Bag,left:u8,cap:u16) {
        let mut keys:Vec<usize>=(0..self.cards.len()).filter(|&j|n(pool,j)>0).collect();
        keys.sort_unstable_by_key(|&j|std::cmp::Reverse(self.shape(j)));
        let mut types=[0usize;6];types[0]=1;
        for &j in &keys{
            for d in (1..=left as usize).rev(){
                for k in 1..=d.min(n(pool,j)as usize){types[d]+=types[d-k]}
            }
        }
        if types[left as usize]<=cap as usize {
            let count=choose(size(pool),left);
            combinations(out,Stock{b:pool,..z},h,0,left,1,count);
            for (_,r,_) in out.iter_mut(){r.b+=bits(z.bot)}
            out.sort_unstable_by_key(|(b,_,_)|self.canonical.iter().enumerate().fold(0u128,|a,(i,j)|a+one(*j)*n(*b,i)as u128));
            self.complete+=1;return
        }
        let all=choose(size(pool),left);
        // All copies of the lead resource are processed first. Ranks
        // [0,absent) exclude it. The complementary stratum includes it.
        let absent=choose(size(pool)-n(pool,keys[0]),left);
        let split=if absent>0 && cap>1 {((absent*cap as u64+all/2)/all).clamp(1,cap as u64-1)}else{0};
        let groups=if split==0 {[(0,all,cap as u64),(0,0,0)]}else{[(0,absent,split),(absent,all-absent,cap as u64-split)]};
        for (start,width,num) in groups {
            let k=num.min(width);
            for m in 0..k {
                let mut rank=start+width*(m*2+1)/(2*k);
                let mut rem=size(pool);let mut need=left;let mut bag=0;
                for &i in &keys{
                    let c=n(pool,i);rem-=c;
                    for q in 0..=need.min(c){
                        let part=choose(rem,need-q);
                        let count=choose(c,q)*part;
                        if rank<count{
                            // Identical physical copies share the residual law.
                            bag+=one(i)*q as u128;need-=q;rank%=part;break
                        }
                        rank-=count;
                    }
                    if need==0{break}
                }
                assert_eq!(need,0);
                let w=width as f64/(all*k)as f64;
                if let Some(v)=out.iter_mut().find(|v|v.0==h+bag){v.2+=w}
                else{out.push((h+bag,Stock{b:z.b-bag,..z},w))}
            }
        }
        self.reduced+=1;
    }
}
