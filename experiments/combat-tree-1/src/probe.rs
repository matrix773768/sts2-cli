// One logical request includes a preceding default at an E2 decision,
// or a fallback inventory inside the narrow autonomy test. No sampling.
thread_local! { static BOUNDARY_STEPS:std::cell::Cell<u64>=const{std::cell::Cell::new(0)}; }
#[derive(Default)]
struct Probe {
    role:u8, code:u64, offset:[u64;5], scans:u64, wins:u64, index:usize,
    visits:Vec<(State,u32)>, offers:Vec<Front>, terminal:Option<Front>,
    each:[u64;4], observed:[u64;4], calls:u64, hit:u64,
}
fn same_front(x:Front,y:Front){
    assert!(x.m==y.m && x.path==y.path && x.len==y.len && x.spent==y.spent && x.turns==y.turns && x.carry==y.carry);
}
fn rerank(g:&Game,root:&State,f:Front,v:Offer,style:u8){
    same_front(f,v.f);
    let w=offer(g,root,f,style);
    assert!(w.base==v.base && w.uses==v.uses && w.hp==v.hp && w.available==v.available
        && w.setup==v.setup && w.attack==v.attack && w.shield==v.shield);
}
impl Propose<'_>{
    fn read_counts(&self)->[u64;5]{[self.w.nodes,self.w.edges,self.w.hits,self.w.trunc,BOUNDARY_STEPS.get()]}
    fn begin(&mut self,s:State,role:u8)->bool{
        if self.measure.role!=0{assert_eq!(code10(s),self.measure.code);return false}
        let start=self.read_counts();
        let m=&mut self.measure;
        m.role=role;m.code=code10(s);m.offset=start;m.scans=0;m.wins=0;m.calls=0;m.hit=0;
        m.visits.clear();m.offers.clear();m.terminal=None;
        true
    }
    fn collected(&mut self){
        let z=self.read_counts();
        let m=&mut self.measure;
        assert!(self.style==2||self.style==0);
        let ends=(self.queue.len()+usize::from(self.win.is_some())) as u64;
        let pass=[z[0]-m.offset[0],z[1]-m.offset[1],m.wins,ends];
        if m.scans==0{
            m.each=pass;
            m.offers.extend(self.queue.iter().map(|v|v.f));
            m.terminal=self.win.map(|v|v.f);
            let mut all=HashMap::<(Move,u32),()>::default();
            let mut available=HashMap::<Move,()>::default();
            for v in self.queue.iter().chain(self.win.iter()){
                all.insert((v.f.m,v.f.spent),());
                if v.f.m.state.won() || self.win.is_none_or(|w|v.f.spent<w.f.spent){
                    available.insert(v.f.m,());
                }
            }
            m.observed=[self.seen.len() as u64,all.len() as u64,available.len() as u64,self.queue.len() as u64];
        }else{
            assert_eq!(m.visits.len(),m.index);
            assert_eq!(m.observed[0],self.seen.len() as u64);
            assert_eq!(m.offers.len(),self.queue.len());
            assert_eq!(m.each[3],ends);
            for i in 0..3{assert_eq!(pass[i],m.each[i]*(m.scans+1));}
            for (&f,&v) in m.offers.iter().zip(&self.queue){rerank(self.game,&self.root,f,v,self.style)}
            assert_eq!(m.terminal.is_some(),self.win.is_some());
            if let Some(f)=m.terminal{rerank(self.game,&self.root,f,self.win.unwrap(),self.style)}
        }
        m.scans+=1;
    }
    fn finish(&mut self,keep:usize){
        let z=self.read_counts();
        let m=&mut self.measure;
        assert!(m.role>0 && m.scans>0 && m.scans<=3 && keep>0);
        print!("K {} {} {} {} {}",m.role,m.code,m.scans,m.calls,m.hit);
        for j in 0..5{print!(" {}",z[j]-m.offset[j]);}
        for v in m.each.iter().chain(m.observed.iter()){print!(" {v}");}
        println!(" {keep}");
        m.role=0;
    }
}
fn inventory(p:&mut Propose,s:State,width:usize,cap:usize)->Option<Vec<Front>>{
    let own=p.begin(s,if width==11{1}else{2});
    p.measure.calls+=1;
    let r=inventory_raw(p,s,width,cap);
    if own{p.finish(r.as_ref().unwrap().len())}
    r
}
fn cheap10(p:&mut Propose,s:State)->Option<Front>{
    let own=p.begin(s,5);
    let r=cheap_raw(p,s);
    if own{p.finish(1)}
    r
}
