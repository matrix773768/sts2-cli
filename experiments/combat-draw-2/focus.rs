impl Search2<'_>{
 fn cut_d(&mut self,j:usize,r:f64)->Option<()>{
    self.can()?;
    self.count_d[0]+=1;
    let a=&self.nodes[0].acts[j];
    let path=a.f.path as usize;let n=a.kids.len();
    let pool=self.pool12.as_mut()?;
    let (row,k,gaps)=pool.cut_d(path,r,n)?;
    self.z.fuel+=1280;self.z.raw+=1;
    let s=handle12(pool,row.id);
    let id=self.intern(s);
    self.states[id].route=if s.won(){4}else{3};
    let t=Trace2{physical:row.real,via:row.via*1000.,turn:if row.turn{1.}else{0.},..Trace2::default()};
    let law=Outcome{id,p:row.p,t};
    let mut q=Credit{law,source:id,init:0.,link:NIL};
    if !s.won(){
        let m=self.price_list(id,false)?;
        self.can()?;
        q.link=self.push(id,m,1,self.reach_d(&law),(0,j),j);
        q.init=self.nodes[q.link].price();
    }
    let a=&mut self.nodes[0].acts[j];
    let prior=&mut a.kids[k].law;
    prior.p=(prior.p-row.p).max(prior.t.physical);
    a.kids.push(q);
    let sum=a.kids.iter().map(|q|q.law.p).sum::<f64>();
    assert!((sum-1.).abs()<1e-9);
    let pool=self.pool12.as_mut().unwrap();
    for (k,q) in a.kids.iter().enumerate(){
        let rem=gaps.iter().filter(|g|g.2==k).map(|g|g.1-g.0).sum::<f64>();
        assert!((q.law.p-q.law.t.physical-rem).abs()<1e-9);
    }
    pool.gaps.insert(path,gaps);self.z.atom+=1;self.count_d[1]+=1;
    self.update(0,j);
    Some(())
 }
 fn focus_d(&mut self){
    let half=opt_d("D2_SHARE",35).min(90);
    let limit=self.z.fuel+self.stop.saturating_sub(self.z.fuel)*half/100;
    let m=self.pool12.is_none();
    let paired=self.flags_d&32!=0;
    let mut lists=vec![];let mut seen=vec![0usize;self.nodes[0].acts.len()];
    if m{
        for a in &self.nodes[0].acts{
            let mut v=vec![];
            for (k,q) in a.kids.iter().enumerate(){
                if q.link==NIL && q.source!=q.law.id{
                    let score=q.law.p*if q.init<=250.{1.75}else{1.};
                    v.push((score,k))
                }
            }
            self.z.fuel+=a.kids.len()as u64*60;
            v.sort_by(|a,b|a.0.total_cmp(&b.0));
            lists.push(v);
        }
    }
    while self.z.fuel<limit && self.can().is_some(){
        let root=&self.nodes[0];
        let mut jobs=vec![];
        for (j,a) in root.acts.iter().enumerate(){
            if !a.open()||a.lo>root.hi+1e-6{continue}
            let delta=((a.v-root.price())/1000.).max(0.);
            let rel=1./((1.+0.12*delta+0.008*delta*delta)*(1.+seen[j]as f64/12.).sqrt());
            if m{
                if let Some(&(x,k))=lists[j].last(){jobs.push((rel*x,j,k,0.,0.))}
            }else if let Some(g)=self.pool12.as_ref().unwrap().gaps.get(&(a.f.path as usize)){
                let mut best=0.;let mut range=(0.,0.);
                for &(l,h,k)in g{
                    let q=&a.kids[k];
                    let spread=((q.law.t.via+q.init+1000.*a.f.spent as f64-a.v).abs()/1000.).min(24.);
                    let v=(h-l)*(1.+spread/12.);
                    if v>best{best=v;range=(l,h)}
                }
                if best>1e-9{jobs.push((rel*best,j,NIL,range.0,range.1))}
            }
        }
        self.z.fuel+=196+23*root.acts.len()as u64;
        let Some(&(_,j,k,l,h))=jobs.iter().max_by(|a,b|a.0.total_cmp(&b.0))else{break};
        seen[j]+=1;
        if m{
            lists[j].pop();self.count_d[3]+=1;
            if self.refine(0,j,k).is_none(){self.z.abort+=1;break}
            self.count_d[4]+=1;
        }else{
            let r=l+(h-l)*[0.491,0.367,0.589,0.437][(self.count_d[1]%4)as usize];
            let second=jobs.iter().filter(|a|a.1!=j).max_by(|a,b|a.0.total_cmp(&b.0)).map(|a|a.1);
            if self.cut_d(j,r).is_none(){self.count_d[2]+=1;break}
            if let Some(other)=second.filter(|_|paired&&self.z.fuel<limit){
                let path=self.nodes[0].acts[other].f.path as usize;
                if self.pool12.as_ref().unwrap().gaps[&path].iter().any(|&(a,b,_)|r>a&&r<b&&b-a>1e-9){
                    if self.cut_d(other,r).is_none(){self.count_d[2]+=1;break}
                    seen[other]+=1;self.count_d[5]+=1;
                }
            }
            if self.count_d[1]>=96{break}
        }
    }
 }
}
