#[derive(Default,Clone,Copy,Debug)]
struct Quote {value:f64,action:Act,pin:u8,paid:u16}
#[derive(Default)]
struct Engine {
    cards:Vec<Card>,vanish:Bag,draw_mask:Bag,
    hands:Map<(Stock,u8,u16),Deal>,menus:Map<Key,Menu>,memo:Map<(Room,u8),f64>,
    now:Map<Hand,Quote>,
    // Per-target pressure and block when it next matters. Incoming
    // is paid only by surviving attackers. Unavoidable payments are separate.
    schedule:Vec<(Hp,Hp,u16)>,energy:u8,weak:u8,frail:u8,dex:i16,
    dual:bool,detail:u8,draws:u8,horizon:u8,tail:f64,intercept:f64,
    frozen:bool,blur:bool,samples:u16,shift:u16,cache:bool,
    generated:u64,kept:u64,trials:u64,visits:u64,limit:u64,aborted:bool,
}
impl Engine{
    fn prepare(&mut self){
        for (j,c)in self.cards.iter().enumerate(){
            if c.draw{self.draw_mask|=63*one(j)}
        }
    }
    fn open(&self,g:Body,h:Bag,stock:Stock)->Hand{
        let q=self.schedule[g.z as usize].1;
        Hand{room:Room{g,stock},h,e:self.energy,shield:std::array::from_fn(|i|if g.hp[i]>0{q[i]}else{0}),..Hand::default()}
    }
    fn due(&self,z:u8,depth:u8,live:bool)->[f64;2] {
        let h=self.schedule[z as usize].0.map(|a|a as f64);
        if !self.blur||live||depth==0{return h}
        let whole=h[0]+h[1];
        let lo=(z+depth-self.detail)as usize;
        let mut sums=[0.;2];
        for &(pair,_,_)in &self.schedule[lo..(lo+self.detail as usize).min(self.schedule.len())]{
            for i in 0..2{sums[i]+=pair[i]as f64}
        }
        if whole==0.{return h}
        let first=whole*sums[0]/(sums[0]+sums[1]);[first,whole-first]
    }
    fn pre(&mut self,mut r:Room,depth:u8)->f64{
        if r.g.hp==[0;2] {return 0.}
        if r.g.z>=self.horizon{return self.intercept+self.tail*(r.g.hp[0]as f64+r.g.hp[1]as f64)}
        if depth==0{
            r.stock=r.stock.mix();
            r.g.v=r.g.v.map(|v|v.min(1))
        }
        if self.cache{if let Some(x)=self.memo.get(&(r,depth)){return *x}}
        let mut cost=0.;
        for &(h,t,w)in self.deal(r.stock,5,self.samples).iter(){
            let s=self.open(r.g,h,t);
            cost+=w*self.pick(s,depth,false).value;
            if self.aborted{return 0.}
        }
        if self.cache{self.memo.insert((r,depth),cost);}
        cost
    }
    fn follow(&mut self,s:Hand,m:Act,depth:u8,live:bool)->(f64,u8){
        let index=(m.end-1)as usize;
        let mut t=s;t.h-=m.used;t.e=m.e;t.d+=m.block;t.shield=m.shield;t.expire+=m.expire;
        t.room.g.power=m.power;t.room.g.v=m.v;t.room.g.hp=m.left(s.room.g.hp);
        t.room.stock.a-=m.gone;
        let mut z=t.room.stock;
        let discard=sub(sub(z.a,self.recycled(z.b)),self.recycled(t.h));
        let in_play=if self.cards[index].burn{0}else{one(index)};
        if self.cards[index].pin{
            let choices=discard-in_play;
            let mut best=(f64::INFINITY,0);
            if choices==0{return (self.pick(t,depth,live).value,0)}
            for j in 0..self.cards.len(){
                if n(choices,j)==0{continue}
                t.room.stock=z;t.room.stock.pin(j);
                let price=self.pick(t,depth,live).value;
                if (price*1e9).round()<(best.0*1e9).round(){best=(price,1+j as u8)}
            }
            return best
        }
        // During the active draw the current card itself cannot be recycled.
        if z.b==0{z.b=discard-in_play}
        if z.b==0||size(t.h)>=10{return(self.pick(t,depth,live).value,0)}
        let mut value=0.;
        for &(plus,rest,p)in self.deal(z,1,if self.samples==0{0}else{self.samples.min(2)}).iter(){
            let mut next=t; next.h+=plus;next.room.stock=rest;
            value+=p*self.pick(next,depth,live).value
        }
        (value,0)
    }
    fn pick(&mut self,s:Hand,depth:u8,live:bool)->Quote{
        if live&&self.cache{if let Some(v)=self.now.get(&s){return *v}}
        self.visits+=1;
        if self.limit>0&&self.visits>self.limit{self.aborted=true;return Quote::default()}
        let g=s.room.g;
        let due=self.due(g.z,depth,live);
        let show=live||self.detail-depth<self.draws;
        let mut best=Quote{value:f64::INFINITY,..Quote::default()};
        let mut rank=(i64::MAX,u16::MAX,u16::MAX,u64::MAX);
        for &m in self.menu(s,show,self.frozen&&!live).iter(){
            if !m.legal(g.hp){continue}
            self.trials+=1;
            let left=m.left(g.hp);
            let mut q=Quote{action:m,value:m.paid as f64,paid:m.paid,..Quote::default()};
            if left!=[0,0]{
                if m.end!=0{
                    let (after,pin)=self.follow(s,m,depth,live);
                    q.value+=after;q.pin=pin;
                }else{
                    let (now,_,bill)=self.schedule[g.z as usize];
                    let threat=(0..2).filter(|&j|left[j]>0).map(|j|due[j]).sum::<f64>();
                    q.value+=(threat-(s.d+m.block)as f64).max(0.)+bill as f64;
                    if q.value>best.value{continue}
                    q.paid=q.value as u16;
                    q.value+=self.pre(m.after(s),if live{self.detail}else{depth.saturating_sub(1)});
                }
            }
            if self.aborted{return Quote::default()}
            let key=((q.value*1e9).round()as i64,left[0]+left[1],q.paid,m.word);
            if key<rank{rank=key;best=q}
        }
        assert!(best.value.is_finite());
        if live&&self.cache{self.now.insert(s,best);}
        best
    }
}
