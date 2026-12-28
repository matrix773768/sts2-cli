// Cartesian product with replacement. A class per position has
    // floor(78/b) or ceil(78/b) elements. Rotation depends only on public
    // cell indices. In particular there is no lookup of the executed roll.
    fn embers(&mut self,i:usize,j:usize,n:u8)->Option<Vec<Credit>>{
        let v=&self.nodes[i];
        let (r,d,p,f)=(if i==0{j}else{v.root},v.d+1,v.p,v.acts[j].f);
        let g=self.data.p.game;let s=self.states[v.id].s;
        let den=78usize.pow(n as u32);
        let b=if n==1||self.cfg.groups==0 {78usize}
              else if self.cfg.study&131072!=0{[0,0,12,8,6][n as usize]}
              else{[0,0,8,6,5][n as usize]};
        let entries=b.pow(n as u32);
        let mut batch=Vec::with_capacity(entries*2);
        let mut total=0usize;
        let mut rows=vec![];let at=Instant::now();
        for cell in 0..entries{
            let mut k=cell;let mut multiplicity=1;
            let mut ticket=0;
            for t in 0..n as usize{
                let z=k%b;k/=b;
                let m=1+(77-z)/b;
                let slot=(cell*31+k*11+t*37+(cell/(t+2))*13)%m;
                ticket=ticket*78+z+b*slot;
                multiplicity*=m
            }
            let u=reveal_generation(g,f.m,ticket as u64).ok()?;
            let id=self.intern(u);
            let t=Trace2::default().go(g,&s,f,&u,0);
            rows.push((id,t,multiplicity));
            total+=multiplicity
        }
        assert_eq!(total,den);
        self.z.law+=at.elapsed().as_nanos();
        self.z.raw+=entries;
        self.z.fuel+=350+entries as u64*1270;
        let unit=1./den as f64;
        for (id,t,m) in rows{
            let k=self.price_list(id,false)?;
            let link=self.push(id,k,d,p*unit,(i,j),r);
            let init=self.nodes[link].price();
            batch.push(Credit{law:Outcome{id,t,p:unit},source:id,link,init});
            if m>1{
                batch.push(Credit{law:Outcome{id,t,p:(m-1)as f64*unit},source:NIL,link:NIL,init});
                self.z.estimates+=m-1;
            }
        }
        self.can()?;
        Some(batch)
    }
