from ctx3 import *
def variant():
    src=q1().replace('if self.model==1','if self.model%10==1').replace('if o.reveal && o.word','if self.model<10 && o.reveal && o.word').replace('if !o.reveal{','if self.model<10 && !o.reveal{')
    src=src.replace('if self.model==0{return 0.}',"""
        assert_eq!(g.i,7);
        if self.model%10==3{
            let total=(0..2).map(|j|g.h[j] as f64+0.75*g.q[j]as f64-4.*g.v[j]as f64).sum::<f64>();
            let base=13.;let mut y=g;let mut value=0.012*total.max(0.);
            for k in 0..10{
                let progress=(k as f64+0.95)*base;
                let alive=((total-progress)/base+0.5).clamp(0.,1.);
                if alive<=0.{break}
                let (next,hit)=advance(y,0);
                let saved=if g.h.contains(&0){0.}else{(0..2).map(|j|{
                    let mut z=y;z.h[j]=0;
                    ((progress-g.h[j]as f64)/base+0.5).clamp(0.,1.)*(hit-advance(z,0).1)as f64
                }).fold(0.,f64::max)};
                value+=alive*(hit as f64-saved-3.3).max(0.5);y=next;
            }
            return (value*1000.).round()/1000.
        }""")
    return focus(src,'self.model%10==4')
def focus(src,test):
    return src.replace('let mut p=g;let mut sum=0.;','let run=|focus:usize|{let mut p=g;let mut sum=0.;').replace('let mut t=p;t.h[j]=0;', 'if focus<2&&focus!=j{continue} let mut t=p;t.h[j]=0;').replace('sum+total*0.012','sum+total*0.012};if '+test+'{run(0).min(run(1))}else{run(2)}')
if __name__=='__main__':gen3('diag',variant())
