// Compile joint feasible envelopes once per hand, effect context and residual budget.
// All costs refer to this public game instance. No cache survives live fights.
type Caps=Rc<Vec<Act>>;
#[derive(Default)]
struct Store {
    caps: Map<(Bag,u8,u8,u8,u8,u8,bool),Caps>,
    changes:Map<(E,u8),E>,
}
fn phase(g:E)->u8{
    if g.i==3 && g.m!=0 {1}
    else if g.i==4 && g.w>0{2}
    else if g.i==5 && g.w>0{3}
    else {0}
}
impl Store {
    fn caps(&mut self,s:State,keep:bool)->Caps {
        let use_draw=keep && s.h[6]+s.h[7]>0;
        let g=s.g;
        let key=(s.h,s.e,phase(g),g.q,g.f/3,u8::from(g.v!=0),use_draw);
        if let Some(a)=self.caps.get(&key){return a.clone()}
        let mut options:Vec<Act>=vec![];
        let mut pool=Vec::with_capacity(24);
        let state=State{d:0,hp:100,..s};
        expand(state,Act{post:g,rem:state.e,..Act::default()},&mut pool,!use_draw);
        // Slot effects survive projection. Damage already includes the public shield.
        for mut a in pool {
            a.pay=a.used[2]+2*a.used[8]+6*a.used[9];
            if a.extra {
                if options.iter().any(|b|b.extra && b.used==a.used && b.x==a.x && b.w%16==a.w%16){continue}
            }else{
                if options.iter().any(|b|!b.extra && b.pay==a.pay && b.x>=a.x && b.block>=a.block){continue}
                options.retain(|b|b.extra || b.pay!=a.pay || b.x>a.x || b.block>a.block);
            }
            options.push(a);
        }
        let v=Rc::new(options);
        self.caps.insert(key,v.clone());
        v
    }
}
fn transform(mut g:E,y:&Act)->E{
    if y.used[2]>0 {
        if g.i==5 && g.w>0 {g.w=0}
        else{g.v+=2}
    }
    g.f+=3*y.used[8]+y.used[9];
    if y.extra {g.q=y.post.q;g}
    else {g.next()}
}
impl Plan {
    fn compact(&mut self,s:State,next:u8,tracked:u8,keep:bool,hit:u32)->VecHP{
        self.work[2]+=1;
        let mut out=[1e8;N];out[0]=0.;
        let attack=if hit==0{s.g.hit()as f64}else{(hit-1)as f64/1e6};
        let mut local:[Option<Prices>; 14]=std::array::from_fn(|_| None);
        for &y in self.store.caps(s,keep).iter(){
            if y.extra {
                // If a real card remains in the bag the draw can move ahead of any
                // commuting prefix. Bash and growth may increase Pommel damage.
                // Empty-bag resolution keeps every prefix, as it changes the discard.
                if s.b!=EMPTY && y.w>15 && (y.w%16==13 || y.used[2]+y.used[8]==0) {
                    self.work[5]+=1;
                    continue
                }
                let mut after=[0.;N];
                self.work[4]+=1;
                let a=Act{post:transform(s.g,&y),block:s.d+y.block,..y};
                extra(self.law.a,s,a,|mut z,p|{
                    z.hp=100;
                    let w=self.compact(z,next,tracked,keep,hit);
                    sum_tab(&mut after,p,&w);
                });
                shift(&mut out,y.x as usize,0.,&after)
            }else{
                let idx=y.pay as usize;
                let v=local[idx].get_or_insert_with(||{
                    self.before_reveal(Need{g:transform(s.g,&y),b:s.b,turns:next,tracked,hit})
                });
                shift(&mut out,y.x as usize,(attack-(s.d+y.block) as f64).max(0.),v)
            }
            self.work[3]+=1;
        }
        out
    }
}
