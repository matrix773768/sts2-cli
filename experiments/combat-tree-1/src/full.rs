// Exact chance law. No sampling call is reachable from this routine.
// Atom p is a product of integer transition probabilities. Equal states
// aggregate conditional expenses. Every open action owns its entire law.
fn coalesce(out:&mut Vec<AtomT>,slot:&mut HashMap<State,usize>,b:AtomT){
    if let Some(&i)=slot.get(&b.s){
        let x=&mut out[i];
        let r=b.p/(x.p+b.p);
        x.fee+=r*(b.fee-x.fee);x.turn+=r*(b.turn-x.turn);
        x.events+=r*(b.events-x.events);x.forced+=r*(b.forced-x.forced);
        x.single+=r*(b.single-x.single);x.p+=b.p;
    }else{slot.insert(b.s,out.len());out.push(b)}
}
impl TreeT<'_>{
    fn law(&mut self,i:usize,f:Front)->Option<(Vec<AtomT>,u8)>{
        let a=AtomT{s:self.nodes[i].s,p:1.,fee:0.,turn:0.,events:0.,forced:0.,single:0.};
        let mut pending=vec![(a,f,0)];let mut out=vec![];let mut slot=HashMap::default();
        while let Some((row,h,k))=pending.pop(){
            if k>=48{self.z.issue=2;return None}
            let time=Instant::now();
            let (den,v)=branches(self.t.p.game,h.m,false);
            assert!(den>0);assert_eq!(v.iter().map(|z|z.1).sum::<u64>(),den);
            self.z.raw+=v.len();
            self.z.law+=time.elapsed().as_nanos();
            if self.z.raw>450000{self.z.issue=3;return None}
            for (s,w) in v{
                if w==0{continue}
                let b=row.step(h,s,w as f64/den as f64,k==0);
                if let Some(next)=self.free(b.s)?{pending.push((b,next,k+1))}
                else{coalesce(&mut out,&mut slot,b)}
            }
        }
        assert!((out.iter().map(|v|v.p).sum::<f64>()-1.).abs()<1e-9);
        Some((out,1))
    }
    // A failed local expansion never changes a quote. Roll back every
    // completed expansion of an unfinished *uniform* level as well.
    fn restore(&mut self,prev:usize,done:Vec<(usize,usize)>){
        for (i,j) in done.into_iter().rev(){
            let a=&mut self.nodes[i].acts[j];
            a.kind=0;a.children.clear();a.v=a.base;
            let node=&mut self.nodes[i];node.win=0;
            if i==0||!self.fixed{
                for (ix,b) in node.acts.iter().enumerate(){if b.v<node.acts[node.win].v-1e-8{node.win=ix}}
            }
            if let Some((p,k))=node.parent{self.backup(p,k)}
        }
        self.nodes.truncate(prev)
    }
    fn search(&mut self,mode:&str,frac:usize,depth:usize)->Option<()>{
        if self.log{self.snapshot(0)}
        if depth==0{return Some(())}
        let uniform=matches!(mode,"A"|"X"|"V");
        for l in 0..if uniform{depth}else{1}{
            let mut tasks=self.queue(l);
            if mode=="V"{tasks.reverse()}
            let prev=self.nodes.len();
            let mut done=vec![];
            if l==1 && self.ni>0{self.z.limit=(self.z.work+self.ni).min(self.nr)}
            for (i,j) in tasks{
                if self.expand(i,j).is_none(){
                    self.restore(prev,done);
                    self.z.abort=if l==0{1}else{3};
                    return Some(())
                }
                done.push((i,j))
            }
            self.z.fin=l+1;
            if l==0{self.z.shallow=self.z.work;}
            if self.log{self.snapshot(l+1)}
        }
        if uniform{return Some(())}
        if self.ni>0{self.z.limit=(self.z.work+self.ni).min(self.nr)}
        self.z.quota=self.z.limit-self.z.work;
        let t=Instant::now();
        let mut heap=std::collections::BinaryHeap::new();
        let mut turn=vec![0;self.nodes[0].acts.len()];
        let mut fill=|i:usize,j:usize,tr:&Self,h:&mut std::collections::BinaryHeap<_>|{
            let k=tr.nodes[i].root;
            let priority=if mode=="R"{turn[k]+=1;-(turn[k] as i64)}else{tr.score(i,j)};
            h.push((priority,std::cmp::Reverse((i,j))));
        };
        for (i,j) in self.queue(1){fill(i,j,self,&mut heap)}
        self.z.order+=t.elapsed().as_nanos();
        while let Some((_,std::cmp::Reverse((i,j))))=heap.pop(){
            if frac>0 && self.z.opens[1]+self.z.opens[2]>=frac{break}
            let start=self.nodes.len();
            if self.expand(i,j).is_none(){
                self.nodes.truncate(start);
                if self.z.issue!=1||self.z.limit==self.nr{self.z.abort=4;}
                break
            }
            let t=Instant::now();
            if depth>2 && self.nodes[i].level==1{
                for k in start..self.nodes.len(){
                    for a in 0..self.nodes[k].acts.len(){
                        if self.nodes[k].acts[a].kind==0{fill(k,a,self,&mut heap)}
                    }
                }
            }
            self.z.order+=t.elapsed().as_nanos();
        }
        if self.queue(1).is_empty(){self.z.fin=2;}
        if self.log{self.snapshot(4)}
        Some(())
    }
}
