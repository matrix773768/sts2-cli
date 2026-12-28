// Reuse a completed conditional law by public state and verified action
// bytes. The representative assignment stays frozen, prices and backup
// are reconstructed per visit. Never reuse an upgraded/selected subtree.
const REVISE:usize=NIL-1;
type Law2=(Vec<Outcome>,Vec<usize>);
#[derive(Default)]
struct Bank2{
    reuse:HashMap<(usize,u128,u8),(usize,usize)>,hits:usize,saved:usize,
    wide:HashMap<usize,Vec<Rate>>,tried:usize,made:usize,added:usize,win:usize,trials:usize,expense:u64
}
impl Search2<'_>{
    fn retrieve(&mut self,id:usize,f:Front)->Option<Law2>{
        if self.cfg.mode>=25{
            // Limit materialized rows even if most were copied for free.
            if self.z.atom>ROWS2{self.z.miss=2;return None}
            if let Some(&(i,j))=self.store.reuse.get(&(id,f.path,f.len)){
                let a=&self.nodes[i].acts[j];
                assert!(a.open() && !different(a.f,f));
                let n=a.kids.len();
                self.z.fuel+=230+245*n as u64;
                self.store.hits+=1;
                self.store.saved+=n;
                return Some(a.kids.iter().map(|r|(r.law,r.source)).unzip())
            }
        }
        let law=self.law2(id,f)?;
        let rep=self.representatives(&law);
        Some((law,rep))
    }
    // One optional request per visited decision. Relative priority scales
    // with path probability, forecast pressure, and hand complexity.
    fn reserve(&self,q:&mut[Track2],i:usize)->u64{
        let mode=self.cfg.mode;
        if !matches!(mode,26..=31|35){return 0}
        let v=&self.nodes[i];
        if v.hi==0. || v.price()<1. {return 0}
        let s=&self.states[v.id].s;
        if s.x[CHOICE]!=0||s.x[18]==0||pile_n(s.h)<2{return 0}
        let complex=s.x[18]>=4||s.x[71]>0||s.x[38]>0||self.data.p.game.enemy==109;
        let mult=match mode{
            26=>0.13,27=>0.5,28=>1.8,
            29|31=>if complex{1.8}else{0.17},
            30|35=>if v.p>=0.12{4.}else{0.},
            _=>0.
        };
        if mult==0.{return 0}
        let t=telegraph(self.data.p.game,s).0.min(42)as f64;
        let gain=mult*v.p*(2.+(v.price()*0.001).min(26.)*0.38+t*0.22);
        let slot=&mut q[v.root];
        slot.todo.push(((gain*1e12).round().max(1.)as i64,Reverse((i,v.win,REVISE))));
        slot.posted+=1;
        1
    }
    fn renew(&mut self,q:&mut[Track2],i:usize)->Option<()>{
        let before=self.z.fuel;
        self.store.tried+=1;
        let id=self.nodes[i].id;
        if self.nodes[i].hi==0.{return Some(())}
        if !self.store.wide.contains_key(&id){
            let t=Instant::now();
            let s=self.states[id].s;
            let g=&mut self.data.p;
            let n=g.w.edges;
            let amount=if self.cfg.mode==30||self.cfg.mode==35{7}else{3};
            let Some(fs)=inventory(g,s,amount,180)else{self.z.miss=5;return None};
            let edges=g.w.edges-n;self.store.trials+=edges as usize;
            self.z.gen+=t.elapsed().as_nanos();
            self.z.menus+=1;self.z.fuel+=800+620*edges;
            self.store.made+=1;
            let mut adds=vec![];
            for f in fs{
                if self.nodes[i].acts.iter().any(|a|!different(f,a.f)){continue}
                adds.push(Rate{f,b:self.bill(f)});
                self.z.leaves+=1;self.z.fuel+=1150;
            }
            self.store.wide.insert(id,adds);
        }
        self.can()?;
        let start=self.nodes[i].acts.len();
        for &u in &self.store.wide[&id]{self.nodes[i].acts.push(Move2::new(u));}
        let end=self.nodes[i].acts.len();
        self.z.fuel+=180+230*(end-start)as u64;
        if end>start{
            self.store.added+=end-start;
            self.update(i,start);
            self.store.win+=usize::from(self.nodes[i].win>=start);
            self.record(5,i,start,end);
            for j in start..end{
                if self.nodes[i].acts[j].need(){self.post(q,i,j,NIL);self.z.pushes+=1;self.z.fuel+=99}
            }
        }
        self.store.expense+=self.z.fuel-before;
        Some(())
    }
}
