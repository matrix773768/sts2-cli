// Fixed total pressure per turn, fixed exposure per attacker per time window.
// Tables use the same allocation options and physical observer as D21.
fn disburse(hp:[u8;2],due:[f64;2],guard:u8)->f64{
    let mut hit=0.;
    for j in 0..2{if hp[j]>0{hit+=due[j]}}
    (hit-guard as f64).max(0.)
}
impl PairActor{
    fn forecast(&self,z:u8,lo:u8,end:u8,far:bool)->[f64;2]{
        let h=enemy(self.i,z).hit;
        let whole=h[0]as f64+h[1]as f64;
        if self.flat{return [whole/2.;2]}
        if !(self.tag==b'S' || (!far&&self.tag==b'K') || (far&&self.tag==b'L')){
            return h.map(|v|v as f64)
        }
        assert!(lo<=z && z<end);
        let mut sums=[0.;2];
        for s in lo..end{
            let hit=enemy(self.i,s).hit;
            for j in 0..2{sums[j]+=hit[j]as f64}
        }
        if sums==[0.;2]{return [0.;2]}
        let left=whole*sums[0]/(sums[0]+sums[1]);
        [left,whole-left]
    }
    fn verify_clock(&self){
        if !matches!(self.tag,b'S'|b'K'|b'L'){return}
        for t in 0..24{
            for k in 0..6{
                let far=k>0;
                let lo=t+1+if far{2+(k-1)*3}else{0};
                let end=if far{(lo+3).min(self.end)}else{lo+2};
                let mut sum=[0.;2];
                for s in lo..end{
                    let y=self.forecast(s,lo,end,far);
                    let actual=enemy(self.i,s).hit;
                    assert!(y.iter().all(|&u|u>=0.));
                    assert!((y[0]+y[1]-actual[0] as f64-actual[1]as f64).abs()<1e-10);
                    for j in 0..2{sum[j]+=y[j]-actual[j]as f64}
                }
                assert!(sum.iter().all(|u|u.abs()<1e-9));
            }
        }
    }
}
