// Additional diagnostic. q holds the mass arriving at this action
// without yet crossing each event. Expectations alone cannot give P(any).
impl Search2<'_>{
    fn passage(&self,i:usize,j:usize,q:[f64;5],out:&mut [f64;10]){
        let a=&self.nodes[i].acts[j];
        if !a.open(){
            // Deterministic pre-reveal part of an unextended fragment.
            // Do not count an unresolved reshuffle as a witnessed draw.
            let f=a.f;
            let src=&self.states[self.nodes[i].id].s;
            let t=Trace2::default().go(self.data.p.game,src,f,&f.m.state,0);
            for k in 0..5{
                if k!=3{out[k+5]+=q[k]*t.once[k];}
            }
            return
        }
        for x in &a.kids{
            let mut cur=q;
            for k in 0..5{
                let p=q[k]*x.law.p;
                let cross=p*x.law.t.once[k];
                out[k]+=cross;
                cur[k]=p-cross;
            }
            if x.link!=NIL{
                self.passage(x.link,self.nodes[x.link].win,cur,out);
            }
        }
    }
    fn report_passage(&self,j:usize){
        let mut out=[0.;10];
        self.passage(0,j,[1.;5],&mut out);
        let mut row=format!("B2 {j}");
        use std::fmt::Write as _;
        for val in out{assert!((-1e-8..1.0000001).contains(&val));write!(&mut row," {}",pico(val)).unwrap();}
        for k in 0..5{assert!(out[k]+out[k+5]<=1.0000001)}
        println!("{row}")
    }
}
