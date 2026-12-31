// g is the public intent after the current segment and before the next observation.
// Coordinate h in a curve asks for minimum expected payment at a demand of h.
// A zero is valid only for an actual lethal or a zero-cost continuation.
type Prices = Rc<VecHP>;
#[derive(Clone, Copy, Hash, PartialEq, Eq)]
struct Need {
    g:E,
    b:Bag,
    turns:u8,
    tracked:u8,
    hit:u32,
}
struct Plan {
    compact_mode:bool,
    store:Store,
    turns:u8,
    detail:u8,
    reveals:u8,
    blur:bool,
    law:Rules,
    before:Map<Need,Prices>,
    menus:Map<(E,Bag,u8,u8,bool),Rc<Vec<Act>>>,
    avg:Map<E,u32>,
    leaf:Prices,
    work:[usize;6],
}
fn sum_tab(x:&mut VecHP,p:f64,y:&VecHP) {
    for i in 1..N{x[i]+=p*y[i]}
}
fn shift(x:&mut VecHP,dmg:usize,pay:f64,y:&VecHP) {
    let n=dmg.min(N-1);
    x[..=n].fill(0.);
    for (to,from) in x[n+1..].iter_mut().zip(&y[1..]) {
        let c=pay+*from;
        if c<*to{*to=c}
    }
}
impl Plan {
    // Cxy = x true future deals, of which first y preserve the effect of extra draws.
    // Bxy keeps the same information except for the predicted timing of incoming damage.
    fn new(a:u8,name:&str,turns:u8)->Option<Self>{
        let bytes=name.as_bytes();
        if bytes.len()!=3 || !matches!(bytes[0],b'C'|b'B'|b'F'|b'U') {return None}
        let detail=bytes[1]-b'0';let reveals=bytes[2]-b'0';
        assert!(detail<=turns && reveals<=detail);
        Some(Self{compact_mode:matches!(bytes[0],b'F'|b'U'),store:Store::default(),turns,detail,reveals,blur:matches!(bytes[0],b'B'|b'U'),law:Rules::new(a),before:Map::default(),menus:Map::default(),avg:Map::default(),leaf:Rc::new(Table::tail().cost),work:[0;6]})
    }
    fn price(&mut self,g:E,b:Bag,h:usize)->f64 {
        let hit=if self.blur {
            let turns=self.turns;
            *self.avg.entry(E{v:0,f:0,..g}).or_insert_with(||1+(attacks(g,turns).iter().sum::<f64>()*1e6/turns as f64).round()as u32)
        }else{0};
        let k=Need{g,b,turns:self.turns,tracked:self.detail,hit};
        self.before_reveal(k)[h]
    }
    fn before_reveal(&mut self,mut k:Need)->Prices {
        if k.turns==0{return self.leaf.clone()}
        k.g.v=k.g.v.min(k.turns);
        if k.tracked==0 {
            // Renewal approximation for distant supply. The one-use card and growth flags
            // persist, the exact order and residual inventory composition are forgotten.
            k.b=rest(self.law.a,k.g.f,EMPTY)
        }
        if let Some(x)=self.before.get(&k){self.work[0]+=1;return x.clone()}
        self.work[1]+=1;
        let mut out=[0.;N];
        let next=k.turns-1;
        let keep=self.turns-k.turns<self.reveals;
        let hands=self.law.deal(k.g.f,k.b);
        eachpost(k.g,|g,w|{
            for &(h,b,p) in hands.iter() {
                let s=State{g,h,b,hp:100,e:3,d:0};
                let t=if self.compact_mode{self.compact(s,next,k.tracked.saturating_sub(1),keep,k.hit)}
                    else{self.allocate(s,next,k.tracked.saturating_sub(1),keep,k.hit)};
                sum_tab(&mut out,w*p,&t)
            }
        });
        let y=Rc::new(out);
        self.before.insert(k,y.clone());y
    }
    fn options(&mut self,s:State,keep:bool)->Rc<Vec<Act>>{
        self.menus.entry((s.g,s.h,s.e,s.d,keep)).or_insert_with(||{
            let raw=all(s,!keep);
            let mut v=Vec::new();
            for a in raw {
                if !a.extra && v.iter().any(|b:&Act|!b.extra && b.post==a.post && b.x>=a.x && b.block>=a.block){continue}
                if a.extra && v.iter().any(|b|b.extra && b.used==a.used && b.post==a.post && b.block==a.block && b.x==a.x && b.w%16==a.w%16){continue}
                v.push(a)
            }
            Rc::new(v)
        }).clone()
    }
    fn allocate(&mut self,s:State,next:u8,tracked:u8,keep:bool,hit:u32)->VecHP{
        self.work[2]+=1;
        let mut out=[1e8;N];out[0]=0.;
        let attack=if hit==0{s.g.hit()as f64}else{(hit-1)as f64/1e6};
        for &y in self.options(s,keep).iter() {
            self.work[3]+=1;
            if y.extra {
                let mut after=[0.;N];
                self.work[4]+=1;
                extra(self.law.a,s,y,|mut z,p|{
                    z.hp=100;
                    let w=self.allocate(z,next,tracked,keep,hit);
                    sum_tab(&mut after,p,&w);
                });
                shift(&mut out,y.x as usize,0.,&after)
            } else {
                let v=self.before_reveal(Need{g:y.post,b:s.b,turns:next,tracked,hit});
                shift(&mut out,y.x as usize,(attack-y.block as f64).max(0.),&v)
            }
        }
        out
    }
}
