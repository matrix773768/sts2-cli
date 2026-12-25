
// Local learned agenda. Original root queue is served first. Each non-reference
// alternate remains available in admission order as well as in its learned rank.
// Lazy invalidation is per *queued item*. There is no board transposition table.
#[derive(Default)]
struct AlternativeBank {
    serial:Vec<Option<Frontier>>,
    ranked:std::collections::BinaryHeap<(i32,std::cmp::Reverse<usize>)>,cursor:usize,
    done:usize,ranked_count:usize,cost:u64,method:usize,trace:Vec<Value>,
}
fn predict(x:&[i32;64])->[f32;4]{
    let mut mid=B1;
    for i in 0..64{
        let scaled=((x[i].clamp(-2000,2000) as f32-MU[i])*SCALE[i]).clamp(-6.0,6.0);
        for j in 0..24{mid[j]+=scaled*W1[j][i]}
    }
    let mut out=B2;
    for i in 0..24{
        let v=mid[i].max(0.);
        for j in 0..4{out[j]+=v*W2[j][i]}
    }
    out
}
fn pair_predict(x:&[i32;64])->[f32;4]{
    let mut mid=pair_model::B1;
    for i in 0..64{
        let scaled=((x[i].clamp(-2000,2000) as f32-pair_model::MU[i])*pair_model::SCALE[i]).clamp(-6.0,6.0);
        for j in 0..24{mid[j]+=scaled*pair_model::W1[j][i]}
    }
    let mut out=pair_model::B2;
    for i in 0..24{
        let v=mid[i].max(0.);
        for j in 0..4{out[j]+=v*pair_model::W2[j][i]}
    }
    out
}
impl AlternativeBank{
    fn pending(&self)->usize{self.serial.len()-self.done}
    fn push(&mut self,node:Frontier,method:usize,base:&Origin,detail:bool){
        self.method=method;
        let t=Instant::now();
        let serial=self.serial.len();
        let x=base.vector(&node);let y=if method>=24{pair_predict(&x)}else{predict(&x)};
        let z=y.map(|q|q.clamp(-8.,6.));
        let raw=match method{
          24|26|27=>z[0]*0.71+z[1]*0.21+z[2]*0.065+z[3]*0.015,
          25=>z[0]*0.92+z[1]*0.05+z[2]*0.03,
          15=>z[0]*0.18+z[1]*0.56+z[2]*0.22+z[3]*0.04,
          17|20|22|23=>z[0]*0.87+z[1]*0.11+z[2]*0.02,
          _=>z[0]*0.57+z[1]*0.30+z[2]*0.09+z[3]*0.04
        };
        let penalty=match method{14=>0.008,15|18=>0.001,17|20|22|23|24..=26=>0.0,27=>0.001,21=>0.0006,_=>0.0035};
        let score=((raw-penalty*(serial as f32))*256.).round()as i32;
        if detail{self.trace.push(json!([serial,node.path,node.next,&x[..],y,score]))}
        self.ranked.push((score,std::cmp::Reverse(serial)));
        self.serial.push(Some(node));
        self.cost+=por::ns(t);
    }
    fn pop(&mut self,keep:bool)->Frontier{
        let stride=match self.method{14=>2,17|20..=27=>0,15=>5,18=>8,_=>4};
        self.done+=1;
        if keep||stride>0&&self.done%stride==0 {
            while self.serial[self.cursor].is_none(){self.cursor+=1}
            let n=self.cursor;self.cursor+=1;
            self.serial[n].take().unwrap()
        }else{
            self.ranked_count+=1;
            while let Some((_,std::cmp::Reverse(i)))=self.ranked.pop(){
                if let Some(node)=self.serial[i].take(){return node}
            }
            unreachable!()
        }
    }
}
