// Reconstruct a proof against earlier versions only. Use the separate
// rules auditor's legal list and physical-slot probability enumerator.
// No access to discovery order, pruning choices or search horizons.
#[derive(Default)]
struct Checker{marked:Vec<u8>,low:u64,high:u64,legal:u64,events:u64,arcs:u64}
impl Checker {
    fn certify(&mut self,g:&Game,d:&Lab,s:State,before:usize,want:u8)->Proof{
        if s.won(){return WIN}
        let Some(cell)=d.map.get(&s)else{return UNKNOWN};
        let mut k=cell.last;
        while k>=before{k=d.log[k].prev}
        if k==0{return UNKNOWN}
        let v=d.log[k];
        // The key is not mutated during verification. Version zero conveys no information.
        let lower=v.lo>0&&want&1!=0&&self.marked[k]&1==0;
        let upper=v.hi<INF&&want&2!=0&&self.marked[k]&2==0;
        if !lower&&!upper{return v}
        self.low+=lower as u64;self.high+=upper as u64;
        let view=generation_view(g,&s).unwrap();
        let here=view.as_ref().unwrap_or(g);
        let mut ids=[0;96];let n=auditor_menu(here,s,&mut ids);assert!(n>0);
        if upper{assert!(ids[..n].contains(&v.a))}
        for &a in &ids[..n]{
            let up=upper&&v.a==a;
            if !lower&&!up{continue}
            self.legal+=1;
            let m=play(here,s,a);let cost=m.cost as u64*UNIT;
            let down=lower&&cost<v.lo;
            if !up&&!down{continue}
            let (den,arr)=if m.state.won(){(1,vec![(m.state,1)])}else{
                let view=generation_view(g,&m.state).unwrap();
                branches(view.as_ref().unwrap_or(g),m,true)
            };
            self.events+=u64::from(m.draw!=0||m.state.x[FORK]>0);
            let mut lower_sum=0u128;let mut upper_sum=0u128;let mut sum=0;
            for (next,w)in arr{
                self.arcs+=1;sum+=w;assert!(w>0);
                let y=self.certify(g,d,next,k,down as u8+2*up as u8);
                if down{lower_sum+=(y.lo as u128)*(w as u128)}
                if up{assert!(y.hi<INF);upper_sum+=(y.hi as u128)*(w as u128)}
            }
            assert!(den>0&&sum==den);
            if down{assert!(lower_sum>=u128::from(v.lo-cost)*den as u128)}
            if up{assert!(v.hi>=cost&&upper_sum<=u128::from(v.hi-cost)*den as u128)}
        }
        self.marked[k]|=want;
        v
    }
}
