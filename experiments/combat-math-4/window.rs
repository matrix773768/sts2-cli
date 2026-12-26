// All rules are taken from the checked x2 transitions; no root identifiers.
fn shots(g:G)->[u8;2] {
    let mut z=[0;2];
    for j in 0..2 {if g.h[j]>0 {let(h,n)=enemy_hit(g.i,g.m,g.s,j);z[j]=h*n}}
    z
}
fn forecast(g:G,h:B,e:u8,a:u8)->([u8;2],u8) {
    let after=advance(advance(g,0).0,0).0;
    let hits=shots(after);
    // Optimistic only. A current direct kill needs no extra turn. A Bash may
    // enable next turn's vulnerability. No conditioning on a realized draw.
    let mut trigger=0;
    let energy=e+2*h[8];
    for j in 0..2{
        let life=g.h[j]+g.q[j];
        if hits[j]==0 {continue}
        let hit=if g.v[j]>0{9}else{6};
        let now=(h[0].min(energy)*hit).max(if h[2]>0&&energy>=2{
            (if g.v[j]>0{12}else{8})+h[0].min(energy-2)*9
        }else{0});
        if g.h[1-j]==0 && life<=now {continue}
        let potential=if a==12 {93}else if g.i==0&&g.w!=0{36}else{45};
        if life<=now+potential+if h[7]>0{9}else{0}{trigger|=1<<j}
    }
    (hits,trigger)
}
impl Search {
    // Enumerate every legal fragment through the next draw or turn resolution.
    // No masks, dominance, pre-draw, identical-result or cost pruning here.
    fn all(&mut self,g:G,h:B,b:B,e:u8,d:u8)->Answer<f64>{
        self.count[0]+=1;
        if self.count[0]+self.visits>self.left{return Err(())}
        let (y,c)=advance(g,d);
        let mut best=c as f64+self.before(0,y,b)?;
        self.count[1]+=1;
        for k in 0..self.program.len{
            let s=self.program.slots[k];
            if h[s.k]==0||s.op.fee>e{continue}
            for j in 0..if s.op.base==0{1}else{2}{
                if s.op.base!=0&&g.h[j]==0{continue}
                let(y,ee,dd,paid)=Program::apply(g,e,d,s,j);
                let mut hh=h;hh[s.k]-=1;
                let v=if y.h==[0,0]{self.count[1]+=1;0.}
                else if s.op.draw>0{
                    self.count[1]+=1;
                    let pool=midpool(self.a,y.f,hh,b);
                    let n=pool.iter().sum::<u8>();assert!(n>0);
                    let mut sum=0.;
                    for u in 0..10{if pool[u]>0{
                        let mut r=pool;r[u]-=1;let mut hand=hh;hand[u]+=1;
                        self.count[2]+=1;
                        sum+=self.all(y,hand,r,ee,dd)?*pool[u]as f64;
                    }}
                    sum/n as f64
                }else{self.all(y,hh,b,ee,dd)?};
                best=best.min(paid as f64+v)
            }
        }
        Ok(best)
    }
    fn tactical(&mut self,g:G,h:B,b:B,e:u8,d:u8)->Answer<f64>{
        self.count[0]+=1;
        if self.count[0]+self.visits>self.left{return Err(())}
        let mut mask=h[8]<<3;
        if b==Z||e==0{mask|=32}
        let list=self.menu(g,e,d,mask);
        let mut keep=[None::<Out>;6];let mut best=f64::INFINITY;
        for &o in list.iter(){
            if !fits(h,o.need){continue}
            self.count[5]+=1;
            if o.reveal{
                // Keep all x2 draw preparations. Evaluate after actual revelation.
                let kept=sub(h,o.need);let pool=midpool(self.a,o.g.f,kept,b);
                let mut sum=0.;let n=pool.iter().sum::<u8>();assert!(n>0);
                self.count[1]+=1;
                for u in 0..10{if pool[u]>0{
                    let mut r=pool;r[u]-=1;let mut hand=kept;hand[u]+=1;
                    self.count[2]+=1;
                    sum+=self.tactical(o.g,hand,r,o.e,o.d)?*pool[u]as f64;
                }}
                best=best.min(o.c as f64+sum/n as f64);continue
            }
            // Min paid with progress, then max overall, individual race and
            // setup (prefer vulnerability even without a kill).
            for k in 0..6{
                let j=k%2;
                let rank=|x:Out| match k{
                    0=>(x.c as i16,cost(x.g)),
                    1=>(cost(x.g),x.c as i16),
                    2|3=>(x.g.h[j]as i16,x.c as i16),
                    _=>(x.g.h[j]as i16-7*x.g.v[j]as i16,x.c as i16)
                };
                if keep[k].map_or(true,|old|rank(o)<rank(old)){keep[k]=Some(o)}
            }
        }
        for k in 0..6{if let Some(o)=keep[k]{
            if keep[..k].iter().any(|a|a.map_or(false,|s|s.word==o.word)){continue}
            self.count[1]+=1;
            let tail=if o.g.h==[0,0]{0.}else{self.before(0,o.g,b)?};
            best=best.min(o.c as f64+tail)
        }}
        assert!(best.is_finite());Ok(best)
    }
}
