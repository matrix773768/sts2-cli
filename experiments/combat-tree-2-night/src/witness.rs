// A public hand can be priced exactly at zero by a checked script from a
// different hand. Candidate bytes transfer, never card availability,
// casualties, prices, dealing laws, or the identity of the post-state.
#[derive(Default)]
struct Proofs2{known:u64,requests:u64,proved:u64,denied:u64,open:u64,edges:u64}
fn replay_free(g:&Game,mut s:State,p:Front,edges:&mut u64)->Option<Front>{
    let mut word=0u128;
    for i in 0..p.len{
        let a=(p.path>>(8*i))as u8;
        let mut list=[0;96];
        let view=generation_view(g,&s).ok()?;
        let game=view.as_ref().unwrap_or(g);
        let n=legal(game,s,&mut list);
        if !list[..n].contains(&a){return None}
        let m=play(game,s,a);
        *edges+=1;
        if m.cost!=0{return None}
        word|=(a as u128)<<(8*i);
        s=m.state;
        if s.won()&&!loss(&s){
            return Some(Front{m,path:word,len:i+1,spent:0,turns:m.turn as u8,carry:()})
        }
        if stop_at(&m){return None}
    }
    None
}
impl Search2<'_>{
    fn safer(&mut self,id:usize,other:usize)->Option<usize>{
        if self.cfg.mode<36 || id==other{return Some(other)}
        if self.states[id].rated!=NIL{
            self.proofs.known+=1;
            return Some(id)
        }
        if self.cfg.mode==36{return Some(other)}
        let k=self.price_list(other,false)?;
        let fs=&self.menus[k];
        let Some(q)=fs.iter().find(|q|q.f.m.state.won()&&!loss(&q.f.m.state)&&q.f.spent==0)else{
            if self.cfg.mode==39 && fs.iter().any(|q|q.b<250.){
                self.proofs.open+=1;return Some(id)
            }
            return Some(other)
        };
        self.proofs.requests+=1;
        let mut n=0;
        let start=Instant::now();
        let s=self.states[id].s;
        let p=replay_free(self.data.p.game,s,q.f,&mut n);
        self.z.gen+=start.elapsed().as_nanos();
        self.proofs.edges+=n;
        self.z.hard+=n as usize;
        self.z.fuel+=280+n*490;
        if let Some(f)=p{
            self.proofs.proved+=1;
            self.states[id].rated=self.menus.len();
            self.menus.push(vec![Rate{f,b:0.}]);
            self.z.leaves+=1;
            Some(id)
        }else{
            self.proofs.denied+=1;
            if self.cfg.mode>=38{self.proofs.open+=1;Some(id)}else{Some(other)}
        }
    }
}
