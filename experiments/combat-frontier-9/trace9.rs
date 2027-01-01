// Offline accounting only. Reuse selected actions and check the sum against the original quotation.
impl Engine{
    fn bill9(&mut self,r:Room,depth:u8,w:f64,tot:&mut[f64;5]){
        if r.g.hp==[0,0]{return}
        if r.g.z==self.horizon{tot[4]+=w*(self.intercept+self.tail*r.g.hp.iter().sum::<u16>()as f64);return}
        let mut a=r;
        if depth==0{a.stock=a.stock.mix();a.g.v=a.g.v.map(|v|v.min(1))}
        for &(h,t,u)in self.deal(a.stock,5,self.proposal((self.detail-depth).min(2)as usize)).iter(){
            let s=self.open(a.g,h,t);
            self.hand9(s,depth,w*u,tot,0)
        }
    }
    fn hand9(&mut self,s:Hand,d:u8,w:f64,b:&mut[f64;5],step:usize){
        let q=self.pick(s,d,false);
        let m=q.action;let g=s.room.g;
        if g.z==0 && step==0{println!("H {} {} {:.16} {:.14} {} {}",s.h,s.room.stock.b,w,q.value,m.word,q.paid)}
        b[g.z as usize]+=w*q.paid as f64;
        let left=m.left(g.hp);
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
