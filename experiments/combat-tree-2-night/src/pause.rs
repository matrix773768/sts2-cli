// A priced forced segment can be a leaf, never a new player decision.
// Codes 5/6 distinguish deferred legal/policy actions from folded ones.
impl Search2<'_>{
    fn pause_draw(&mut self,id:usize,f:Front,category:u8)->bool{
        if self.cfg.study&1==0 || self.cfg.por==0 || self.cfg.mode<6 ||
           !f.m.turn || f.m.draw<2 || f.m.state.won(){return false}
        assert!(matches!(category,1|2));
        // A pre-existing rated state (notably the root) may be shared.
        // Do not replace a live menu, even for a returned forced state.
        if self.states[id].rated!=NIL{return false}
        let b=self.bill(f);
        self.states[id].rated=self.menus.len();
        self.menus.push(vec![Rate{f,b}]);
        self.z.leaves+=1;self.z.fuel+=1150;
        self.states[id].route=4+category;
        true
    }
}

fn add_distinct(set:&mut Vec<Front>,f:Front){
    if set.iter().all(|&a|different(a,f)){set.push(f)}
}
fn options_first(p:&mut Propose,s:State,mut fs:Vec<Front>,study:usize)->Vec<Front>{
    let g=p.game;
    if fs[0].m.state.won() && !loss(&fs[0].m.state) && fs[0].spent==0{return fs}
    if study&4!=0 && s.x[CHOICE]==0 && p.root==s && HP.iter().filter(|&&j|s.x[j]>0).count()>=2{
        // Guarantee a focal attack without spending a potion if possible.
        // Use the actual post-transition queue, including interrupted turns.
        for &k in &HP{
            if s.x[k]==0{continue}
            if let Some(q)=p.queue.iter().filter(|q|q.uses==0 && q.f.m.state.x[k]<s.x[k])
                .min_by_key(|q|(q.f.m.state.x[k]as i32*80+q.f.spent as i32*65+q.hp*10,q.rank(0))){
                let f=boundary(g,s,q.f);
                p.w.edges+=f.len as u64;
                add_distinct(&mut fs,f);
            }
        }
    }
    if study&2==0 || s.x[CHOICE]!=INSANITY && (s.x[CHOICE]!=0 || items(&s)==0){return fs}
    let view=generation_view(g,&s).expect("legal generation");
    let game=view.as_ref().unwrap_or(g);
    let mut list=[0;96];let n=legal(game,s,&mut list);
    for &a in &list[..n]{
        let choose=s.x[CHOICE]==INSANITY;
        if !choose && !matches!(a,82|87){continue}
        let m=play(game,s,a);p.w.edges+=1;
        if !choose{
            if matches!(m.state.x[CHOICE],INSANITY|REDRAW){
                add_distinct(&mut fs,short_front(m,a));
            }
            continue
        }
        if stop_at(&m){add_distinct(&mut fs,short_front(m,a));continue}
        // The cost choice is public before this segment. Each eligible
        // physical type gets an independent continuation, stopping again
        // on the next real boundary.
        if let Some(after)=inventory(p,m.state,1,180){
            for mut f in after{
                if f.len>=CAP{continue}
                f.len+=1;f.path=(f.path<<8)|u128::from(a);f.spent+=u32::from(m.cost);
                add_distinct(&mut fs,f);
            }
        }
    }
    fs
}
