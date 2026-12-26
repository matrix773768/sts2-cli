// Conditional race for one target. Current block belongs to the defender.
fn reach_now(h:B, energy:u8, vul:bool, artifact:bool)->u8 {
    let e=energy+2*h[8];
    let a=if vul{9}else{6};
    let raw=a*h[0].min(e);
    if h[2]==0||e<2{return raw}
    raw.max((if vul{12}else{8})+h[0].min(e-2)*if vul||!artifact{9}else{6})
}
// R first is sufficient before a nonempty-pool reveal. When reshuffling,
// spent cards change the pool. C additionally tries the pre-draw hand orders.
fn race(mask:u8,h:B,b:B,e:u8,life:u8,v:bool,art:bool,complete:bool)->f64 {
    if life==0 || reach_now(h,e,v,art)>=life{return 1.}
    if h[7]==0 || e+2*h[8]==0{return 0.}
    let mut best=0f64;
    if e>0{
        let mut kept=h;kept[7]-=1;
        let pool=midpool(mask,0,kept,b);
        let mut wins=0u8;
        for j in [0,2,8]{
            if pool[j]==0{continue}
            let mut x=kept;x[j]+=1;
            if reach_now(x,e-1,v,art)>=life{wins+=pool[j]}
        }
        best=wins as f64/pool.iter().sum::<u8>()as f64;
    }
    if h[8]>0 && (e==0 || complete&&b==Z){
        let mut x=h;x[8]-=1;best=best.max(race(mask,x,b,e+2,life,v,art,complete))
    }
    if complete && b==Z {
        if h[0]>0 && e>=1{
            let mut x=h;x[0]-=1;
            best=best.max(race(mask,x,b,e-1,life.saturating_sub(if v{9}else{6}),v,art,true))
        }
        if h[2]>0 && e>=2 {
            let mut x=h;x[2]-=1;
            best=best.max(race(mask,x,b,e-2,life.saturating_sub(if v{12}else{8}),v||!art,false,true))
        }
    }
    best
}
impl Search {
    fn event(&mut self,g:G,b:B)->f64{
        let hits=shots(g);
        let mut saved=0f64;
        for j in 0..2{
            if hits[j]==0{continue}
            let life=g.h[j]+g.q[j];let v=g.v[j]>0;let art=g.i==0&&g.w!=0;
            let bound=if self.a==12 {63}else if v{27}else{18};
            if life>bound{self.count[9]+=1;continue}
            let key=(b,life,v,art);
            let prob=if let Some(p)=self.races.get(&key){self.count[7]+=1;*p}else{
                let list=self.draw.entry((b,0)).or_insert_with(||Rc::new(hands(self.a,0,b))).clone();
                let mut sum=0.;
                for &(h,left,p)in &list.1{
                    self.count[6]+=1;
                    let q=race(self.a,h,left,3,life,v,art,self.model==8);
                    sum+=q*p as f64;
                }
                let prob=sum/list.0 as f64;
                self.count[8]+=1;
                self.races.insert(key,prob);prob
            };
            saved=saved.max(prob*hits[j]as f64)
        }
        saved
    }
}
