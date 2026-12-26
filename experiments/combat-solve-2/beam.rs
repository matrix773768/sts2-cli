// A segment ends *at* the first draw, random event, turn change or kill.
// Only complete terminal paths contribute to the estimate.
fn life(s:&State)->u32{
    [0,1,2,57].iter().map(|&k|s.x[k] as u32).sum()
}
#[derive(Clone,Copy)]
struct Front{m:Move,spent:u32,path:u128,len:u8,turns:u8}
impl Front{
    fn rank(&self,r:u32)->(u32,u32,u128){
        (self.spent*10+life(&self.m.state)*r,self.spent,self.path)
    }
}
#[derive(Default)]
struct Counts{
    nodes:u64,edges:u64,hits:u64,fast:u64,barriers:u64,truncated:u64,discarded:u64,
    rows:u64,drawn:u64,depth:u8,turns:u8,closed:u64,open:u64,peaks:u64,guards:u64
}
struct Search<'a>{
    g:&'a Game, mode:u8, c:Counts, width:usize, picks:usize,
    seen:HashMap<State,u32>,cut:u64,limit:u64,queue:Vec<Front>,best:u32
}
const MAX:u32=u32::MAX;
fn select(v:&mut [Front],n:usize,root:bool)->Vec<Front>{
    if v.len()<=n{return v.to_vec()}
    // Stable on insertion ties. Include both ends of the cost-damage tradeoff
    // and reserve a reveal and a turn boundary when available.
    let mut out=Vec::new();
    let mut tail=v;
    for i in 0..n{
        let scale=[5,2,11,4,6,3][i%6];
        let k=tail.iter().enumerate().min_by_key(|(_,r)|{
            let less=match i{0=>r.m.turn,1=>!r.m.turn,_=>false};
            (less,r.rank(scale))
        }).unwrap().0;
        tail.swap(0,k);out.push(tail[0]);tail=&mut tail[1..]
    }
    if root{out.sort_by_key(|r|r.path)}
    out
}
// No state is shared across separate quotes. The local transposition
// table only discards an identical state reached for no less paid damage.
impl Search<'_>{
    fn visit(&mut self,s:State,spent:u32,path:u128,len:u8,turns:u8,root:bool){
        if spent>=self.best{return}
        if self.c.edges>=self.limit||self.c.nodes>=self.cut||len==16{self.c.truncated+=1;return}
        if let Some(v)=self.seen.get(&s){if *v<=spent{self.c.hits+=1;return}}
        self.seen.insert(s,spent);
        self.c.nodes+=1;
        let mut a=[0;96];let n=legal(self.g,s,&mut a);let hot=self.mode!=0&&simple(self.g,&s);
        self.c.guards+=hot as u64;
        for &act in a[..n].iter().rev(){
            if self.c.edges>=self.limit{self.c.truncated+=1;return}
            self.c.edges+=1;
            let m=if usable(self.g,hot,act){
                self.c.fast+=1;
                let m=short(self.g,s,act);
                if self.mode==2{same_move(m,play(self.g,s,act))}
                m
            }else{play(self.g,s,act)};
            let q=spent+m.cost as u32;
            if q>=self.best{continue}
            let word=path|((act as u128)<<(len*8));
            let t=turns+u8::from(m.turn);
            if m.state.won(){
                self.best=q;self.c.closed+=1;
                if root{self.queue.push(Front{m,spent:q,path:word,len:len+1,turns:t})}
            }else if m.turn||m.draw!=0||m.state.x[FORK]!=0{
                if t<16{self.queue.push(Front{m,spent:q,path:word,len:len+1,turns:t})}
                else{self.c.truncated+=1}
            }else{
                self.visit(m.state,q,word,len+1,t,root)
            }
        }
    }
    fn chance(&mut self,m:Move,n:usize)->(u64,Mass,u64,u64){
        let (d,rows)=branches(self.g,m,false);
        self.c.barriers+=1;self.c.rows+=rows.len()as u64;
        self.c.peaks=self.c.peaks.max(rows.len()as u64);
        assert!(d>0 && rows.iter().map(|x|x.1).sum::<u64>()==d);
        if rows.len()<=n{self.c.drawn+=rows.len() as u64;return(d,rows,0,d)}
        // Midpoints in the deterministic order of the count expansion.
        let mut out=Vec::new();let mut p=0;let mut unseen=d;
        for (s,w) in rows{
            let mut a=0;
            for j in 0..n{
                let i=(((2*j+1)as u128*d as u128)/(2*n)as u128)as u64;
                if p<=i&&i<p+w{a+=1}
            }
            if a!=0{unseen-=w;out.push((s,a))}
            p+=w;
        }
        self.c.drawn+=out.len()as u64;
        (n as u64,out,unseen,d)
    }
    fn beam(&mut self,s:State,t:u8,allowance:u64)->u32{
        if s.won(){return 0}
        self.best=MAX;
        self.limit=self.c.edges+allowance;
        let mut fringe=vec![(s,0,t)];
        for depth in 1..=36{
            if fringe.is_empty()||self.best==0||self.c.edges>=self.limit{break}
            self.c.depth=self.c.depth.max(depth);
            self.seen.clear();self.queue.clear();
            for (v,y,turns) in fringe.drain(..){
                self.c.turns=self.c.turns.max(turns);
                self.cut=self.c.nodes+256;
                // Fixed turn in a local equivalence class. No off-by-one reuse.
                self.seen.clear();
                self.visit(v,y,0,0,turns,false);
            }
            if self.best==0{break}
            let best=self.best;
            self.queue.retain(|r|r.spent<best);
            let chosen=select(&mut self.queue,self.width*3,false);
            self.c.discarded+=(self.queue.len()-chosen.len())as u64;
            for r in chosen{
                let (_,mass,_,_)=self.chance(r.m,1);
                let v=mass[0].0;
                if v.won(){self.best=self.best.min(r.spent);self.c.closed+=1;continue}
                if fringe.iter().any(|&(x,y,t)|x==v&&y<=r.spent&&t<=r.turns){continue}
                if fringe.len()<self.width{fringe.push((v,r.spent,r.turns))}
                else{self.c.discarded+=1;break}
            }
        }
        if self.best==MAX{self.c.open+=1}
        self.best
    }
    fn search(&mut self,s:State)->Result5<(Front,f64,u64,u64,Mass)>{
        self.cut=1400;self.limit=12000;
        self.visit(s,0,0,0,0,true);
        let mut best=self.best as f64;
        let mut choice=self.queue.iter().find(|r|r.m.state.won()&&r.spent==self.best).map(|&v|(v,best,0,1,vec![]));
        self.queue.retain(|v|!v.m.state.won()&&v.spent<self.best);
        let n=if life(&s)<=14&&self.queue.len()<=16{16}else{7};
        let candidates=select(&mut self.queue,n,true);
        self.c.discarded+=(self.queue.len()-candidates.len())as u64;
        for r in candidates{
            if r.spent as f64>=best{continue}
            let (den,mass,missing,total)=self.chance(r.m,self.picks);
            let mut price=0u64;let mut valid=true;
            for &(x,w) in &mass{
                let q=self.beam(x,r.turns,34000);
                if q==MAX{valid=false;break}
                price+=w*q as u64
            }
            if !valid{continue}
            let value=r.spent as f64+price as f64/den as f64;
            if value<best{best=value;choice=Some((r,value,missing,total,mass))}
        }
        choice.ok_or("no-terminal")
    }
}
fn plan(g:&Game,s:State,x:&mut Tokens)->Result5<String>{
    let mode=num(x);let width=num(x);let picks=num(x);
    let mut b=Search{g,mode,width,picks,c:Counts::default(),seen:HashMap::default(),cut:0,
        limit:0,queue:Vec::new(),best:MAX};
    let result=b.search(s);
    let c=b.c;
    let stats=format!("{} {} {} {} {} {} {} {} {} {} {} {} {} {} {}",
       c.nodes,c.edges,c.fast,c.hits,c.barriers,c.rows,c.drawn,c.truncated,c.discarded,c.depth,c.turns,c.closed,c.open,c.peaks,c.guards);
    if let Ok((r,val,miss,total,support))=result{
        let mut out=format!("{stats} {} {} {val} {miss} {total}",r.path,r.len);
        for (s,_) in support {out.push_str(&format!(" {}",write_state(s)))}
        Ok(out)
    }else{Ok(format!("{stats} open"))}
}
