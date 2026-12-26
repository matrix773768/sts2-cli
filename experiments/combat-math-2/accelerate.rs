// One book per quote. Never publish interrupted subtrees.
const LOCAL_CAP:usize=48000;
const TAIL_CAP:usize=24000;
type Short=[u8;18];
#[derive(Default)]
struct Book{
    simple:bool, pure:u16,
    solved:HashMap<Key,(Bounds,u8)>, tail:HashMap<Short,Bounds>,
    seen:HashMap<Key,u32>, chance_seen:HashMap<(State,u8,u8,u8,u8,usize,bool),bool>,
    c:[u64;32],
}
thread_local! {static LAST:std::cell::Cell<[u64;32]>=std::cell::Cell::new([0;32]);}
impl Drop for Engine{
    fn drop(&mut self){
        let b=&mut self.book;
        b.c[0]=self.nodes;b.c[1]=self.edges;b.c[2]=self.leaves;b.c[3]=self.lookups;
        b.c[4]=self.table.len()as u64;b.c[5]=b.solved.len()as u64;b.c[6]=b.tail.len()as u64;
        b.c[7]=b.seen.len()as u64;
        b.c[27]=b.solved.capacity()as u64;b.c[28]=b.tail.capacity()as u64;
        b.c[29]=b.simple as u64;
        LAST.with(|slot|slot.set(b.c))
    }
}
impl Book {
    fn new(g:&Game,s:State)->Self{
        let mut b=Book::default();
        if !matches!(g.enemy,0|4|7|19)||g.razor{return b}
        for (i,&v) in s.x.iter().enumerate(){
            if v!=0&&!matches!(i,0..=24|27|32|35|42..=43|53..=56|143){return b}
        }
        for j in 0..g.n{
            let c=g.cards[j];
            match c.kind{
                0|1|4|5|12 if c.energy>0=>b.pure|=1<<j,
                2|3|6|7|10|19|28|77|78=>(),
                _=>return b,
            }
        }
        b.simple=true;
        b
    }
    #[inline]
    fn clean(&self,a:u8)->bool{(1..=64).contains(&a)&&self.pure&(1<<((a-1)/4))!=0}
}
// A slot choice fixes the printed level, payment and target. Only for a certified
// nonlethal commuting interval. No unresolved trigger can read the intermediate block.
#[inline]
fn copies(g:&Game,mut s:State,a:u8,count1:u8)->State{
    let k=((a-1)/4)as usize;let j=((a-1)%4)as usize;
    let c=g.cards[k];let cards=one(k)*count1 as u128;
    s.h-=cards;s.r+=cards;
    s.x[E]-=count1*c.energy;
    if c.block>0{s.x[D]+=(c.block+s.x[DEX])*count1}
    if c.hit>0{
        let scale=if s.x[PW]>0{75}else{100};
        let dmg=strike_points(c.hit as u16+s.x[STR]as u16,scale,s.x[VUL+j]>0);
        let amount=dmg*count1*if c.kind==12{2}else{1};
        s.hit(j,amount);s.x[D]+=s.x[RAGE]*count1;
    }
    s
}
#[derive(Clone,Copy)]
struct Stage{state:State,parent:usize,act:u8,copies:u8,first:u8}
impl Engine{
    #[inline]
    fn timed_legal(&mut self,s:State,v:&mut [u8;96])->usize{
        if TRACE{
            let start=Instant::now();let n=legal(&self.game,s,v);
            self.book.c[9]+=1;self.book.c[10]+=n as u64;self.book.c[11]+=start.elapsed().as_nanos()as u64;n
        }else{legal(&self.game,s,v)}
    }
    #[inline]
    fn timed_move(&mut self,s:State,a:u8)->Move{
        if TRACE{
            let start=Instant::now();let m=play(&self.game,s,a);
            self.book.c[12]+=1;self.book.c[13]+=start.elapsed().as_nanos()as u64;
            self.book.c[14]+=m.state.won()as u64;m
        }else{play(&self.game,s,a)}
    }
    fn leaf2(&mut self,s:State)->Bounds{
        let use_cache=LEAF&&self.book.simple;
        let key:Short=s.x[..18].try_into().unwrap();
        if use_cache{
            if let Some(&v)=self.book.tail.get(&key){
                self.book.c[15]+=1;
                if PROVE{assert!(self.terminal(s).up==v.up)}
                return v
            }
        }
        let clock=if TRACE{Some(Instant::now())}else{None};
        let val=self.terminal(s);
        if let Some(t)=clock{self.book.c[16]+=t.elapsed().as_nanos()as u64;self.book.c[17]+=1}
        if use_cache&&self.book.tail.len()<TAIL_CAP{self.book.tail.insert(key,val);}
        val
    }
    // Reject the whole interval if even an overestimate permits a kill. The
    // screen also prevents phase changes, on-kill effects and lethal truncation.
    fn batchable(&self,s:State,opts:&[u8])->bool{
        if !self.book.simple||s.x[CHOICE]!=0||s.x[WAIT]!=0||s.x[E]<2{return false}
        let mut count1=0;let mut damage=[0u32;2];
        for &a in opts{
            if !self.book.clean(a){continue}
            count1+=1;
            let k=((a-1)/4)as usize;let c=self.game.cards[k];
            if c.hit==0{continue}
            let j=((a-1)%4)as usize;
            if j>=2{return false}
            let per=strike_points(c.hit as u16+s.x[STR]as u16,100,s.x[VUL+j]>0)as u32;
            damage[j]+=per*(count(s.h,k).min(s.x[E]/c.energy))as u32*if c.kind==12{2}else{1};
            if damage[j]>=s.x[j]as u32{return false}
        }
        count1>=2
    }
    #[inline]
    fn compare2(best:&mut Bounds,choice:&mut u8,v:Bounds,a:u8){
        if v.up<best.up||(DP2&&v.up==best.up&&a!=0&&(*choice==0||a<*choice)){*choice=a}
        best.lo=best.lo.min(v.lo);best.up=best.up.min(v.up)
    }
    fn dp2(&mut self,s:State,t:u8,r:u8,opts:&[u8])->Result5<(Bounds,u8)>{
        // Stage j is the subset of classes already processed. Zero copies
        // propagate a state unchanged. Full state equality, not a damage frontier.
        let mut arena=vec![Stage{state:s,parent:0,act:0,copies:0,first:0}];
        let mut layer=vec![0usize];
        for &a in opts{
            if !self.book.clean(a){continue}
            let k=((a-1)/4)as usize;let mut index=HashMap::default();let mut next=vec![];
            for &p in &layer{
                let old=arena[p];let v=old.state;
                for n in 0..=count(v.h,k).min(v.x[E]/self.game.cards[k].energy){
                    let y=if n==0{v}else{copies(&self.game,v,a,n)};
                    let first=if old.first>0||n==0{old.first}else{a};
                    let slot=index.entry(y).or_insert_with(||{next.push(arena.len());arena.push(old);arena.len()-1});
                    if arena[*slot].state!=y||n==0||first<arena[*slot].first{
                        arena[*slot]=if n==0{old}else{Stage{state:y,parent:p,act:a,copies:n,first}};
                    }
                }
            }
            layer=next;
        }
        let mut best=Bounds{lo:INF,up:INF};let mut choice=0;
        for &p in &layer{
            let y=arena[p];let mut v=[0;96];let n=self.timed_legal(y.state,&mut v);
            if y.first!=0{
                self.nodes+=1;if self.nodes>self.limit{return Err("nodes")}
                let mut q=p;
                while arena[arena[q].parent].first!=0{q=arena[q].parent}
                assert!(arena[q].copies>0&&arena[q].act==y.first)
            }
            for &a in &v[..n]{
                if self.book.clean(a){self.book.c[20]+=1;continue}
                let m=self.timed_move(y.state,a);
                if m.cost>0&&self.unit(t,r).mul(m.cost as u64)>best.up{continue}
                let b=self.edge(m,t,r)?;
                Self::compare2(&mut best,&mut choice,b,if y.first==0{a}else{y.first});
            }
        }
        Ok((best,choice))
    }
    fn pick(&mut self,s:State,t:u8,r:u8)->Result5<(Bounds,u8)>{
        self.expand(s,t,r,0)
    }
    fn expand(&mut self,s:State,t:u8,r:u8,floor:u8)->Result5<(Bounds,u8)>{
        self.nodes+=1;
        if self.nodes>self.limit{return Err("nodes")}
        let key=(s,t,r);
        if TRACE{
            let n=self.book.seen.entry(key).or_default();*n+=1;
            if *n>1{self.book.c[if t==1{24}else{25}]+=1;if r<self.rolls{self.book.c[26]+=1}if s.x[CHOICE]!=0{self.book.c[30]+=1}}
        }
        let cache=MEMO&&floor==0;
        if cache{
            if let Some(&z)=self.book.solved.get(&key){self.book.c[18]+=1;return Ok(z)}
        }
        let mut opts=[0u8;96];let n=self.timed_legal(s,&mut opts);let opts=&opts[..n];
        let dispatch=if TRACE{Some(Instant::now())}else{None};
        let batched=GROUP&&(floor>0||self.batchable(s,opts));
        if let Some(x)=dispatch{self.book.c[31]+=x.elapsed().as_nanos()as u64}
        if batched{self.book.c[19]+=1}else if GROUP{self.book.c[21]+=1}
        let answer=if DP2&&batched{self.dp2(s,t,r,opts)?}else{
            let mut best=Bounds{lo:INF,up:INF};let mut choice=0;
            for &act in opts{
                if batched&&self.book.clean(act){
                    if act<floor{self.book.c[20]+=1;continue}
                    let k=((act-1)/4)as usize;let card=self.game.cards[k];
                    let top=count(s.h,k).min(s.x[E]/card.energy);
                    // Quantity q is chosen once. Resume at the next class or
                    // execute any noncommuting event, including deliberate stop.
                    for q in (1..=top).rev(){
                        let y=if DIRECT{
                            self.book.c[22]+=1;
                            let next=copies(&self.game,s,act,q);
                            if PROVE{
                                let mut base=s;
                                for _ in 0..q{
                                    let step=play(&self.game,base,act);
                                    assert!(step.cost==0&&step.draw==0&&!step.turn&&!step.state.won());
                                    base=step.state;
                                }
                                assert_eq!(base,next);
                            }
                            next
                        }else{
                            let mut z=s;
                            for _ in 0..q{z=self.timed_move(z,act).state}
                            z
                        };
                        self.edges+=1;
                        let val=self.expand(y,t,r,act+1)?.0;
                        Self::compare2(&mut best,&mut choice,val,act);
                        if best.up==ZERO&&!PLAIN{break}
                    }
                }else{
                    let m=self.timed_move(s,act);
                    if !PLAIN&&m.cost>0&&self.unit(t,r).mul(m.cost as u64)>best.up{self.book.c[23]+=1;continue}
                    let val=self.edge(m,t,r)?;
                    Self::compare2(&mut best,&mut choice,val,act);
                }
                if best.up==ZERO&&!PLAIN{break}
            }
            (best,choice)
        };
        assert!(answer.0.lo!=INF&&answer.0.lo<=answer.0.up);
        if cache&&self.book.solved.len()<LOCAL_CAP{self.book.solved.insert(key,answer);}
        Ok(answer)
    }
}
