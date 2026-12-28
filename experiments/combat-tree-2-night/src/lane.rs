// A heap inside each root action. A fresh comparison of the incumbents
// takes place before every pop. This allows an older runner-up to receive
// work as soon as the price of the leader rises. All scores are scheduling
// hints; a quote made by a representative is never treated as a bound.
#[derive(Default)]
struct Track2{todo:BinaryHeap<Job2>,used:u64,posted:u64,pops:usize,refines:usize}
impl Search2<'_>{
    fn post(&self,lanes:&mut[Track2],i:usize,j:usize,k:usize){
        let v=&self.nodes[i];let a=&v.acts[j];
        let r=if i==0{j}else{v.root};
        let lane=&mut lanes[r];lane.posted+=1;
        let key=if self.cfg.rotate(){-(lane.posted as i64)}else{
            let (s,mass,cost,old,scale)=if k!=NIL{
                let u=&a.kids[k];
                let s=&self.states[u.law.id].s;
                let scale=if self.states[u.law.id].rated!=NIL{4.0}else{1.0};
                (s,v.p*u.law.p,1.,u.init,scale)
            }else{
                let f=a.f;let s=&a.f.m.state;
                let t=if s.x[FORK]!=0{8.0}
                  else if f.m.draw==0{0.3}
                  else{
                    let prior=pile_n(s.b);let n=f.m.draw;
                    let (m,n)=if prior<n{(pile_n(s.r),n-prior)}else{(prior,n)};
                    let d=f64::from(n.min(m.saturating_sub(n)));
                    1.+(d*0.62).powi(2)*f64::from(m.saturating_sub(3))
                  };
                let winning=if j==v.win{1.52}else{1.};
                let close=(a.v-v.price()).max(0.)*0.001;
                (s,v.p,t,a.v-a.f.spent as f64*1000.,winning/(1.+0.44*close))
            };
            let t=telegraph(self.data.p.game,s).0.min(42)as f64;
            let danger=if s.x[121]>0 && t>=s.x[120]as f64{35.}
                else if s.x[381]>0 || s.x[376]>0 || s.x[380]!=0 || s.x[378]>0{10.}
                else{0.};
            let harm=2.0+(old.max(0.)*0.001).min(26.)*0.38+t*0.22+danger;
            let approx=if k!=NIL{0.66}else{1.};
            let mut gain=mass*scale*approx*harm/(0.67+cost.sqrt()).powf(0.75);
            if (17..=24).contains(&self.cfg.mode) {
                // Include the price gaps at *all* current internal choices.
                // Discount the proposal at insertion only. Neither a later
                // correction nor a switch removes it from the queue.
                let mut child=i;
                let mut at=j;
                let mut path=1.;
                while child!=0{
                    let w=&self.nodes[child];
                    let d=((w.acts[at].v-w.price())*0.001).max(0.);
                    if w.win!=at{path*=0.62/(1.+d*0.67);}
                    (child,at)=w.parent;
                }
                let depth=if self.cfg.mode<=20{1.42}else{1.98};
                let tilt=f64::powi(depth,v.d.min(5)as i32);
                gain*=(0.05+path)*tilt;
                if k!=NIL{gain*=1.65}
            }
            (gain*1e12).round().max(1.)as i64
        };
        lane.todo.push((key,Reverse((i,j,k))))
    }
    fn post_kids(&mut self,q:&mut[Track2],i:usize,j:usize)->u64{
        let mut count=0;
        for (k,c)in self.nodes[i].acts[j].kids.iter().enumerate(){
            if c.link==NIL && c.law.id!=c.source{
                self.post(q,i,j,k);count+=1;
            }
        }
        count
    }
    fn publish(&mut self,q:&mut[Track2],prev:usize,group:Option<(usize,usize)>){
        let clock=Instant::now();
        let mut n=0;
        if let Some((i,j))=group{n+=self.post_kids(q,i,j)}
        for i in prev..self.nodes.len(){
            if i==0{
                for j in 0..self.nodes[i].acts.len(){n+=self.post_kids(q,i,j)}
            }else if self.nodes[i].d<self.cfg.depth{
                for (j,a)in self.nodes[i].acts.iter().enumerate(){
                    if a.need(){self.post(q,i,j,NIL);n+=1}
                }
            }
        }
        self.z.pushes+=n;
        self.z.fuel+=n*99;
        self.z.order+=clock.elapsed().as_nanos();
    }
    fn priority(&self,r:usize,t:&Track2)->f64{
        let Some(&(val,_))=t.todo.peek()else{return -1.};
        let root=&self.nodes[0];
        let a=&root.acts[r];
        if self.cfg.rotate(){return 1./(1.+t.used as f64)}
        let delta=(a.v-root.price()).max(0.)*0.001;
        let spread=if a.hi.is_finite(){((a.hi-a.lo)*0.001).clamp(0.,9.)}else{9.};
        // Keep both competitors live. Over-investing in a small law can
        // otherwise put an expensive alternative several reveals behind.
        let floor=(a.lo-root.price()).max(0.)*0.001;
        let bias=1.+0.12*delta*delta+0.28*floor;
        let lead=if r==root.win{1.15}else{1.};
        let share=1.+t.used as f64/18_000_000.;
        if (17..=24).contains(&self.cfg.mode) {
            let margin=1.+0.54*delta+0.27*delta*delta+0.8*floor;
            return val as f64*lead*(0.9+0.04*spread)/(margin*(1.+t.used as f64/6_000_000.).powf(0.66))
        }
        val as f64*lead*(0.9+0.04*spread)/(bias*share.sqrt())
    }
    fn allocate(&mut self){
        let mut q:Vec<Track2>=(0..self.nodes[0].acts.len()).map(|_|Track2::default()).collect();
        self.publish(&mut q,0,None);
        self.z.open_cost=self.z.fuel;
        while self.can().is_some(){
            let at=Instant::now();
            let mut leader=0;let mut best=-1.;
            for (r,t)in q.iter().enumerate(){
                let v=self.priority(r,t);
                if v>best{best=v;leader=r}
            }
            let lane=&mut q[leader];
            let Some((_,Reverse((i,j,k))))=lane.todo.pop()else{break};
            let prev=self.nodes.len();
            let charge=self.z.fuel;
            self.z.pops+=1;
            self.z.fuel+=196+13*q.len()as u64;
            self.z.order+=at.elapsed().as_nanos();
            let a=&self.nodes[i].acts[j];
            // These are deferrals under the fixed retained menu. No route
            // is removed and all installed quotes remain in the backup.
            if !self.cfg.rotate() && (a.lo>self.nodes[i].hi+1e-6 ||
                    self.nodes[0].acts[leader].lo>self.nodes[0].hi+1e-6){
                self.z.ignored+=1;continue
            }
            if k==NIL{
                if self.expand(i,j).is_none(){break}
                self.publish(&mut q,prev,Some((i,j)));
                self.z.up_cost+=self.z.fuel-charge;
            }else{
                if self.refine(i,j,k).is_none(){self.z.abort+=1;break}
                self.publish(&mut q,prev,None);
                self.z.split_cost+=self.z.fuel-charge;
                q[leader].refines+=1
            }
            q[leader].used+=self.z.fuel-charge;
            q[leader].pops+=1
        }
        if self.cfg.flags&1!=0{
            for (j,t)in q.iter().enumerate(){
                println!("T {j} {} {} {} {} {}",t.posted,t.pops,t.refines,t.used,t.todo.len())
            }
        }
    }
}
