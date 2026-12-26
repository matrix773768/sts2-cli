// Joint third-turn evaluator for R/RB. No fourth deal.
// For a fixed split of Strikes the only order that matters is the number
// of Strikes before Bash on its own target. Fill idle energy with Defends.
// A terminal play needs no end action, no further attacks or future value.
impl Search {
    #[inline]
    fn target(&mut self,g:G,b:B,d:u8,paid:u8)->f64 {
        self.count[1]+=1;
        if g.h==[0,0]{return paid as f64}
        let (y,c)=advance(g,d);
        let now=(paid+c)as f64;
        if self.model==12||self.model==20{return now}
        let n=b.iter().sum::<u8>();
        let key=if n<5{(y,0,0,0)}else{(y,n,b[0],0)};
        now+if let Some(&v)=self.tail.get(&key){self.count[7]+=1;v}else{
            let value=self.leaf(y,b,-1.);
            self.count[8]+=1;
            if self.tail.len()<300000{self.tail.insert(key,value);}
            value
        }
    }
    fn direct(&mut self,g:G,h:B,b:B,e:u8,d:u8)->f64{
        let mut best=f64::INFINITY;
        for blood in 0..=h[8]{
            let energy=e+2*blood;
            if blood>0 && h[0]+2*h[2]+h[1]<=e{continue}
            for bash in 0..=if h[2]>0&&energy>=2{2}else{0}{
                if bash>0&&g.h[bash-1]==0{continue}
                let rem=energy-if bash==0{0}else{2};
                for left in 0..=if g.h[0]==0{0}else{rem.min(h[0])}{
                    for right in 0..=if g.h[1]==0{0}else{(rem-left).min(h[0]-left)}{
                        let guard=d+5*h[1].min(rem-left-right);
                        let amount=[left,right];
                        'order:for before in 0..=if bash==0{0}else{amount[bash-1]}{
                            let mut y=g;
                            for j in 0..2{
                                let n=amount[j];
                                let v=g.v[j]>0;
                                let power=if v{9}else{6};
                                let mut dmg=n*power;
                                if bash==j+1{
                                    let art=g.i==0&&g.w!=0;
                                    if art{y.w=0}else{y.v[j]+=2}
                                    dmg=before*power+if v{12}else{8}+(n-before)*if art{power}else{9};
                                    let last=if before==n{if v{12}else{8}}else if art{power}else{9};
                                    if dmg-last>=g.h[j]+g.q[j]{continue 'order}
                                }else if n>0 && dmg-power>=g.h[j]+g.q[j]{continue 'order}
                                (y.h[j],y.q[j])=absorb(g.h[j],g.q[j],dmg);
                            }
                            best=best.min(self.target(y,b,guard,blood*3))
                        }
                    }
                }
            }
        }
        best
    }
    // Empty draw pile: all plays before R change the discard pool.
    // Otherwise any such prefix can be replayed after drawing (hand cap
    // cannot bind here, initial energy is 3, R supplies only block).
    fn reveal(&mut self,g:G,h:B,b:B,e:u8,d:u8)->Answer<f64>{
        let mut best=f64::INFINITY;
        if e>0{
            let mut x=h;x[7]-=1;
            let p=midpool(self.a,0,x,b);let mut sum=0.;
            for j in 0..10{if p[j]>0{
                let mut r=p;r[j]-=1;let mut hand=x;hand[j]+=1;
                self.count[2]+=1;
                sum+=self.known(g,hand,r,e-1,d+8)?*p[j]as f64
            }}
            best=sum/p.iter().sum::<u8>()as f64
        }
        if b==Z||e==0{
            for k in 0..self.program.len{
                let s=self.program.slots[k];
                if s.k==7||h[s.k]==0||s.op.fee>e{continue}
                for j in 0..if s.op.base==0{1}else{2}{
                    if s.op.base!=0&&g.h[j]==0{continue}
                    let(y,ee,dd,c)=Program::apply(g,e,d,s,j);
                    if y.h==[0,0]{continue}
                    let mut x=h;x[s.k]-=1;
                    best=best.min(c as f64+self.reveal(y,x,b,ee,dd)?)
                }
            }
        }
        Ok(best)
    }
    fn known(&mut self,g:G,h:B,b:B,e:u8,d:u8)->Answer<f64>{
        self.count[0]+=1;
        if self.count[0]+self.visits>self.left{return Err(())}
        let v=self.direct(g,h,b,e,d);
        if h[7]>0 && v>0.{Ok(v.min(self.reveal(g,h,b,e,d)?))}else{Ok(v)}
    }
    fn window5(&mut self,g:G,b:B)->Answer<f64>{
        let a=self.a;
        let list=self.draw.entry((b,0)).or_insert_with(||Rc::new(hands(a,0,b))).clone();
        let mut sum=0.;
        for &(h,left,w)in &list.1{
            self.count[5]+=1;
            sum+=self.known(g,h,left,3,0)?*w as f64;
        }
        let val=sum/list.0 as f64;
        Ok(if self.model==12{val+self.leaf(g,b,-2.)}else{val})
    }
}
