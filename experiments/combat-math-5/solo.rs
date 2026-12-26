// A single surviving target has just two immediate options: maximum legal
// defense or lethal. Overkill cannot improve the zero-tail terminal.
// Under the solo G, fixed phase/bag/vulnerability, reducing HP never hurts:
// each alive factor, and the remaining-HP penalty, is nondecreasing in HP.
// So Bash-first (when used) and filling spare defense suffice for S as well.
impl Search {
    fn solo(&mut self,g:G,h:B,b:B,e:u8,d:u8)->f64{
        let j=(g.h[0]==0)as usize;
        let life=g.h[j]+g.q[j];let v=g.v[j]!=0;let art=g.i==0&&g.w!=0;
        let mut best=f64::INFINITY;
        if self.model==14 {
            let hit=shots(g)[j];self.count[1]+=1;
            for blood in 0..=h[8]{
                let mut available=h;available[8]=blood;
                let energy=e+2*blood;
                let loss=if reach_now(available,e,v,art)>=life{0}
                    else{hit.saturating_sub(d+5*h[1].min(energy))};
                best=best.min((loss+3*blood)as f64);
                if best<=3.{break}
            }
            return best
        }
        for blood in 0..=h[8]{
            let energy=e+2*blood;
            if best<=(3*blood)as f64{break}
            for bash in 0..=h[2].min(energy/2){
                let rest=energy-2*bash;
                let power=if v||bash>0&&!art{9}else{6};
                let mut y=g;
                if bash>0{if art{y.w=0}else{y.v[j]+=2}}
                for n in (0..=rest.min(h[0])).rev(){
                    let dmg=power*n+bash*if v{12}else{8};
                    if dmg>=life{return best.min((3*blood)as f64)}
                    y.h[j]=g.h[j]-dmg.saturating_sub(g.q[j]);
                    best=best.min(self.target(y,b,d+5*h[1].min(rest-n),3*blood));
                    if n<=rest.saturating_sub(h[1]){break}
                }
            }
        }
        best
    }
}
