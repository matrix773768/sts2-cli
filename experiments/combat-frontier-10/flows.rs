// Replay only the chosen edges of the public model on an independent accumulator.
impl Engine{
    fn bill9(&mut self,r:Room,depth:u8,w:f64,tot:&mut[f64;65]){
        if r.g.hp==[0,0]{return}
        if r.g.z==self.horizon{tot[4]+=w*(self.intercept+self.tail*r.g.hp.iter().sum::<u16>()as f64);return}
        let mut a=r;
        if depth==0{a.stock=a.stock.mix();a.g.v=a.g.v.map(|v|v.min(1))}
        for &(h,t,u)in self.deal(a.stock,5,self.proposal((self.detail-depth).min(2)as usize)).iter(){
            let s=self.open(a.g,h,t);
            self.hand9(s,depth,w*u,tot,0)
        }
    }
    fn hand9(&mut self,s:Hand,d:u8,w:f64,b:&mut[f64;65],step:usize){
        let q=self.now[&s];
        let m=q.action;let g=s.room.g;
        let j=5+g.z as usize*15;
        if step==0 {
            b[j]+=w;
            for i in 0..2{
                b[j+1+i]+=w*g.hp[i] as f64;
                let hit=if g.wake>0 && i==0{self.wake[(g.z-g.wake)as usize].0}else{self.schedule[g.z as usize].0[i]};
                if g.hp[i]>0{b[j+3+i]+=w*hit as f64}
            }
            let mut best=0;let mut shield=0;let mut flex=0;
            for &a in self.menu(s,self.detail-d<self.draws,self.frozen).iter(){
                if !a.legal(g.hp){continue}
                let h=a.left(g.hp);
                let pay=g.hp[0]-h[0]+g.hp[1]-h[1];best=best.max(pay);
                shield=shield.max(a.block);
                // Only a single feasible prefix can certify joint supply.
                flex=flex.max(a.block.min(pay));
            }
            b[j+5]+=w*best as f64;b[j+6]+=w*shield as f64;b[j+7]+=w*flex as f64;
        }
        b[j+8]+=w*m.block as f64;
        b[j+9]+=w*m.paid as f64;
        b[j+10]+=w*(m.end!=0)as u8 as f64;
        b[g.z as usize]+=w*q.paid as f64;
        let left=m.left(g.hp);
        if left==[0,0] || m.end==0{
            b[j+11]+=w*left[0]as f64;b[j+12]+=w*left[1]as f64;
            b[j+13]+=w*(left==[0,0])as u8 as f64;
            b[j+14]+=w*m.power as f64;
        }
        if left==[0,0]{return}
        if m.end==0{
            let mut y=m.after(s);
            let eel=self.sleep_hp>5000;
            if g.wake==0 && (if eel {left[0]<=self.sleep_hp-5000}else{left[0]<self.sleep_hp&&self.schedule[..=g.z as usize].iter().all(|x|x.0[0]==0)}){y.g.wake=g.z+1}
            self.bill9(y,d.saturating_sub(1),w,b);
            return
        }
        let j=m.end as usize-1;
        let mut t=s;t.h-=m.used;t.e=m.e;t.d+=m.block;t.shield=m.shield;t.expire+=m.expire;
        t.room.g.power=m.power;t.room.g.v=m.v;t.room.g.hp=left;
        t.room.stock.a-=m.gone;
        if self.cards[j].pin{
            if q.pin!=0{t.room.stock.pin(q.pin as usize-1)}
        }else{
            let mut z=t.room.stock;
            if z.b==0{z.b=z.a-self.recycled(t.h)-if self.cards[j].burn{0}else{one(j)}}
            if z.b!=0 && size(t.h)<10{
                for &(plus,stock,p)in self.deal(z,1,self.proposal(3)).iter(){
                    let mut a=t;a.h+=plus;a.room.stock=stock;self.hand9(a,d,w*p,b,step+1)
                }
                return
            }
        }
        self.hand9(t,d,w,b,step+1)
    }
}
