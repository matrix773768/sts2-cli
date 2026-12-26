// Finite-horizon loss envelopes. Units are chosen per remaining turn and
// remaining paid-for chance boundaries. Integer overflow and missing actions abort.
#[derive(Copy,Clone)]
struct Bounds{lo:U,up:U}
const UNPROVEN:Bounds=Bounds{lo:ZERO,up:INF};
const FREE:Bounds=Bounds{lo:ZERO,up:ZERO};
impl U{
    fn wide(self,m:u128)->U{
        if m<=u64::MAX as u128{return self.mul(m as u64)}
        if self==INF{return INF}
        let mut val=self.mul(m as u64);
        let mut shifted=self.mul((m>>64)as u64);
        assert_eq!(shifted.0[N-1],0);
        shifted.0.rotate_right(1);val.plus(shifted,1);val
    }
    fn accumulate(&mut self,z:U,m:u128){
        if m<=u64::MAX as u128{self.plus(z,m as u64)}
        else{self.plus(z.wide(m),1)}
    }
}
impl Bounds{
    fn add(&mut self,r:Self,n:u128){
        self.lo.accumulate(r.lo,n);self.up.accumulate(r.up,n)
    }
    fn times(&mut self,n:u128){self.lo=self.lo.wide(n);self.up=self.up.wide(n)}
}
type Key=(State,u8,u8);
type Result5<T>=Result<T,&'static str>;
struct Engine{
    game:Game, mode:u8, rolls:u8, deal_unit:u128, roll_unit:u128, unit:Vec<Vec<U>>,
    nodes:u64,limit:u64,cap:usize,lookups:u64,edges:u64,leaves:u64,
    table:HashMap<(State,u8,u8,u8,u8,usize,bool),Bounds>,
    bags:HashMap<(Bag,Bag,u8),Rc<Deal>>,
    witness:HashMap<Key,u8>,used:HashMap<Key,bool>,
}
impl Engine{
    fn unit(&self,t:u8,m:u8)->U{self.unit[t as usize][m as usize]}
    fn terminal(&self,s:State)->Bounds{
        if self.mode!=3{return UNPROVEN}
        let total=(0..4).map(|j|s.x[loc(HP,j)] as f64+0.75*s.x[loc(SHIELD,j)]as f64-4.*s.x[loc(VUL,j)]as f64).sum::<f64>();
        let base=(13.+s.x[STR]as f64*2.).min(24.);
        let mut y=s;let mut value=0.012*total.max(0.);
        for k in 0..10{
            let progress=(k as f64+0.95)*base;
            let alive=((total-progress)/base+0.5).clamp(0.,1.);
            if alive<=0.{break}
            let total_hit=(0..4).map(|j|{let (d,n)=intent_damage(self.game.enemy,y,j);d as f64*n as f64}).sum::<f64>();
            let saved=(0..4).filter(|&j|s.x[loc(HP,j)]>0).map(|j|{
                let (d,n)=intent_damage(self.game.enemy,y,j);
                ((progress-s.x[loc(HP,j)]as f64)/base+0.5).clamp(0.,1.)*d as f64*n as f64
            }).fold(0.,f64::max);
            let targets=(0..4).filter(|&j|s.x[loc(HP,j)]>0).count();
            value+=alive*(total_hit-if targets>1{saved}else{0.}-3.3).max(0.5);
            let next=end_turn(&self.game,y);y=next.state;
            if next.intents!=0{y.x[PH]=next.intents.trailing_zeros()as u8}
        }
        let v=unit_one().mul((value*1000.).round()as u64);Bounds{lo:v,up:v}
    }
    fn integrate(&mut self,m:Move,t:u8,credit:u8)->Result5<Bounds>{
        let (s,n)=prepare(m);
        let key=(s,n,t,credit,m.intents,m.after,m.turn);
        if let Some(&v)=self.table.get(&key){self.lookups+=1;return Ok(v)}
        if self.table.len()>=self.cap{return Err("memo")}
        let scale=if m.turn{self.deal_unit}else{self.roll_unit};
        let mut z=FREE;
        if self.mode==1||self.mode==2||s.x[FORK]!=0{
            let (d,opts)=branches(&self.game,m,self.mode==1||self.mode==2);
            assert_eq!(scale%d as u128,0);
            for (y,w) in opts.into_iter().rev(){
                if y.won(){continue}
                let (r,_)=self.pick(y,t,credit)?;
                z.add(r,w as u128*(scale/d as u128));
            }
        }else{
            let h=self.bags.entry((s.b,s.r,n)).or_insert_with(||Rc::new(grouped(s.b,s.r,n))).clone();
            let d=h.den*phase_sum(self.game.enemy,m.intents);
            assert_eq!(scale%d as u128,0,"unit {scale} denominator {d}");
            for j in 0..8{
                if m.intents!=0&&m.intents&(1<<j)==0{continue}
                for &r in &h.rows{
                    let mut y=finish(s,r,m.after);
                    if m.intents!=0{y.x[PH]=j}
                    let (b,_)=self.pick(y,t,credit)?;
                    z.add(b,(r.3*phase_mass(self.game.enemy,m.intents,j))as u128*(scale/d as u128))
                }
                if m.intents==0{break}
            }
        }
        self.table.insert(key,z);
        Ok(z)
    }
    fn edge(&mut self,m:Move,t:u8,r:u8)->Result5<Bounds>{
        self.edges+=1;
        let mut v=if m.state.won(){FREE}
        else if m.turn{
            let mut a=if t==1{
                self.leaves+=1;
                if self.mode==3{
                    let mut v=FREE;
                    for j in 0..8{
                        if m.intents!=0&&m.intents&(1<<j)==0{continue}
                        let mut x=m.state;if m.intents!=0{x.x[PH]=j}
                        v.add(self.terminal(x),(self.deal_unit/phase_sum(self.game.enemy,m.intents)as u128)*phase_mass(self.game.enemy,m.intents,j)as u128);
                        if m.intents==0{break}
                    }
                    v
                }else{UNPROVEN}
            }else{self.integrate(m,t-1,self.rolls)?};
            for _ in 0..r{a.times(self.roll_unit)}
            a
        }else if m.draw>0{
            if r==0{return Err("draw-credit")}
            self.integrate(m,t,r-1)?
        }else{
            self.pick(m.state,t,r)?.0
        };
        if m.cost>0{v.add(Bounds{lo:self.unit(t,r),up:self.unit(t,r)},m.cost as u128)}
        Ok(v)
    }
    fn pick(&mut self,s:State,t:u8,r:u8)->Result5<(Bounds,u8)>{
        self.nodes+=1;
        if self.nodes>self.limit{return Err("nodes")}
        assert!(!s.won()&&t>0);
        let mut actions=[0u8;96];
        let n=if self.mode==1||self.mode==2{auditor_menu(&self.game,s,&mut actions)}else{legal(&self.game,s,&mut actions)};
        assert!(n>0);
        if self.mode==2{
            let key=(s,t,r);let act=*self.witness.get(&key).ok_or("missing")?;
            if !actions[..n].contains(&act){return Err("illegal")}
            self.used.insert(key,true);
            return Ok((self.edge(play(&self.game,s,act),t,r)?,act))
        }
        let mut best=Bounds{lo:INF,up:INF};let mut choice=0;
        for &act in &actions[..n]{
            let m=play(&self.game,s,act);
            if self.mode!=1&&m.cost>0&&self.unit(t,r).mul(m.cost as u64)>best.up{continue}
            let val=self.edge(m,t,r)?;
            let better=val.up<best.up||(best.up==INF&&val.lo<best.lo);
            if better{choice=act}
            best.lo=best.lo.min(val.lo);best.up=best.up.min(val.up);
            if best.up==ZERO&&self.mode!=1{break}
        }
        assert!(best.lo!=INF&&best.lo<=best.up);
        Ok((best,choice))
    }
    fn collect(&mut self,s:State,t:u8,r:u8)->Result5<()>{
        if self.witness.contains_key(&(s,t,r)){return Ok(())}
        let (v,a)=self.pick(s,t,r)?;
        if v.up==INF{return Err("unclosed")}
        self.witness.insert((s,t,r),a);
        let m=play(&self.game,s,a);
        if m.state.won(){return Ok(())}
        let (dt,rr)=if m.turn{(t-1,self.rolls)}else{(t,r-u8::from(m.draw>0))};
        if dt==0{return Err("bad-horizon")}
        for (y,_) in branches(&self.game,m,false).1{if !y.won(){self.collect(y,dt,rr)?}}
        Ok(())
    }
}
// Reverse traversal, independently assemble legality and conditional mass.
fn auditor_menu(g:&Game,s:State,v:&mut [u8;96])->usize{
    if s.x[REFLECTED]>0{v[0]=0;return 1}
    let mut n=0;
    for a in (0u8..=93).rev(){
        if s.x[STAMPEDE]==2&&a!=0{continue}
        let enabled=match a{
            0=>s.x[CHOICE]==0,
            81=>!matches!(s.x[CHOICE],0|9|10|12|13|14|15|16|17),
            82|83=>s.x[CHOICE]==0&&s.x[POT]!=0&&(a==83||!matches!(s.x[POT],2|FAIRY)),
            84..=86=>s.x[CHOICE]==0&&s.x[POT]==2&&s.x[(a-84)as usize]!=0,
            92=>s.x[CHOICE]==0&&s.x[POT]==2&&s.x[57]!=0,
            93=>s.x[CHOICE]==0&&s.x[CHEAP]!=0&&s.x[57]!=0&&g.cards[s.x[CHEAP]as usize-1].target==1,
            87|91=>s.x[CHOICE]==0&&pair(s.x[POT]).is_some(),
            88..=90=>s.x[CHOICE]==0&&s.x[CHEAP]>0&&{
                let card=g.cards[s.x[CHEAP]as usize-1];
                !locked(g,s,card)&&(if card.target==1{s.x[(a-88)as usize]>0}else{a==88})
            },
            65..=80 if s.x[CHOICE]==17=>{
                let j=(a-65)as usize;
                count(s.h,j)!=0&&g.cards[j].up==0&&g.cards[..g.n].iter().any(|c|c.kind==g.cards[j].kind&&c.up!=0)
            },
            65..=80 if s.x[CHOICE]==15=>{
                let j=(a-65)as usize;
                count(s.h,j)!=0&&!ghosted(g.cards[j],s,j)
            },
            65..=80=>s.x[CHOICE]!=0&&count(if matches!(s.x[CHOICE],11|13|16){s.h}else if matches!(s.x[CHOICE],12|14){s.b}else{s.r},a as usize-65)>0,
            _=>{
                let j=((a-1)%4)as usize;let k=((a-1)/4)as usize;
                let c=printed(g,s,k);s.x[CHOICE]==0&&k<g.n&&!locked(g,s,c)&&!matches!(c.kind,3|33|36|53|INFECTION|BLADE)&&s.x[E]>=price(c,s,k)&&count(s.h,k)>u8::from(s.x[CHEAP]==k as u8+1)&&
                    if c.target!=1{j==0}else{j<4&&s.x[loc(HP,j)]>0}
            }
        };
        if enabled{v[n]=a;n+=1}
    }
    n
}
fn unit_one()->U{let mut v=ZERO;v.0[0]=1;v}
