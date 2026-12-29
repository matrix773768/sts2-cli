// Diagnostics only. Use distinct physical, assigned and scheduling masses.
fn opt_d(name:&str,default:u64)->u64{
    std::env::var(name).ok().map(|s|s.parse().unwrap()).unwrap_or(default)
}
impl Search2<'_>{
    fn real_d(&self,o:&Outcome)->f64{
        if self.pool12.is_none(){o.p}else{o.t.physical}
    }
    fn reach_d(&self,o:&Outcome)->f64{
        if self.flags_d&2!=0{self.real_d(o)}else{o.p}
    }
    fn weight_d(&self,q:&Credit)->f64{
        if self.flags_d&1!=0{self.real_d(&q.law)}else{q.law.p}
    }
    fn coverage_d(&self,i:usize,j:usize,m:f64,level:usize,late:bool,hit:bool,v:&mut [f64;12]){
        if m==0.{return}
        let n=&self.nodes[i];let a=&n.acts[j];
        if !a.open(){v[if a.f.m.state.won(){4}else{5}]+=m;return}
        for q in &a.kids{
            let physical=self.real_d(&q.law);
            let p=physical*m;
            v[6]+=m*(q.law.p-physical);
            if q.link==NIL{
                v[if q.source==q.law.id{4}else{7}]+=p;
            }else{
                let w=&self.nodes[q.link];
                let turn=late||q.law.t.turn>0.;
                let free=w.free();
                if free && level<3{v[level]+=p}
                if turn&&free&&!hit{v[3]+=p}
                v[8]+=m*(q.law.p-physical)*(w.price()-q.init).abs()*0.001;
                v[9]+=p*(w.price()-q.init).abs()*0.001;
                self.coverage_d(q.link,w.win,p,level+usize::from(free),turn,hit||(turn&&free),v)
            }
        }
    }
    // Re-evaluate the committed tree under the unamplified backup. The schedule is held fixed.
    fn shadow_d(&self)->Vec<f64>{
        let mut vals=vec![0.;self.nodes.len()];
        let mut list=Vec::new();
        for (i,n) in self.nodes.iter().enumerate().rev(){
            let mut best=f64::INFINITY;
            for a in &n.acts{
                let x=if !a.open(){a.b}else{
                    let mut m=1000.*a.f.spent as f64;
                    for q in &a.kids{
                        let price=if q.link==NIL{q.init}else{vals[q.link]};
                        let p=self.real_d(&q.law);
                        m+=q.law.p*q.law.t.via+p*price+(q.law.p-p)*q.init;
                    } m
                };
                if x<best-1e-8{best=x}
                if i==0{list.push(x)}
            }
            vals[i]=best
        }
        list
    }
    fn log_d(&self,index:u64,pre:usize,post:usize,ns:u128,risk:u128){
        use std::io::Write;
        use serde_json::{Value as Json,json};
        let Ok(file)=std::env::var("D2_OUT")else{return};
        if file.is_empty(){return}
        let root=&self.nodes[0];
        let frozen=self.shadow_d();
        let mut f=vec![];
        for (j,a)in root.acts.iter().enumerate(){
            let mut m=[0.;12];
            self.coverage_d(0,j,1.,0,false,false,&mut m);
            assert!((m[4..8].iter().sum::<f64>()-1.).abs()<1e-7);
            let path=if let Some(h)=&self.pool12{json!(h.fronts[a.f.path as usize].seq)}
                     else{json!([a.f.path.to_string(),a.f.len])};
            let mut via=0.;let mut init=0.;let mut diff=0.;
            for q in &a.kids{
                via+=q.law.p*q.law.t.via;init+=q.law.p*q.init;
                diff+=self.weight_d(q)*(self.value(q)-q.init);
            }
            if a.open(){assert!((a.v-1000.*a.f.spent as f64-via-init-diff).abs()<1e-4)}
            f.push(json!([path,a.b,a.v,frozen[j],a.lo,a.hi,a.stamp,m,via,init,diff,a.kids.len()]))
        }
        let mut detail:Vec<Json>=vec![];
        let mut hp=0.;let mut borrow=0.;let mut full=0;let mut e=0;let mut assigned=0.;let mut invalid=0;
        let verbose=opt_d("D2_TRACE",0)!=0;
        for (i,n)in self.nodes.iter().enumerate(){
            let mut actions=vec![];
            for a in &n.acts{
                let mut kids=vec![];
                let mut missing=0.;
                for q in &a.kids{
                    let p=self.real_d(&q.law);
                    let gap=if q.link==NIL&&q.source!=q.law.id{q.law.p}else{q.law.p-p};
                    assert!(gap>=-1e-10);
                    missing+=gap;
                    if q.link!=NIL{assigned+=q.law.p;hp+=p;}
                    if verbose{
                        kids.push(json!([q.law.p,p,q.law.t.via,q.init,if q.link==NIL{-1}else{q.link as i64},
                            q.law.id,q.source,q.law.t.turn]));
                    }
                }
                if a.open(){
                    borrow+=missing;e+=1;
                    if missing<1e-12{full+=1}else if a.hi.is_finite(){invalid+=1}
                }
                if verbose{actions.push(json!([a.f.spent,a.b,a.v,a.lo,a.hi,a.f.m.state.won(),kids]))}
            }
            if verbose{detail.push(json!([n.d,n.win,n.p,n.id,actions]))}
            let _=i;
        }
        let z=&self.z;
        let record=json!({"clock":[ns,risk],"idx":index,"pre":pre,"post":post,"menu":f,
            "tree":detail,"work":[z.fuel,self.nodes.len(),z.commits,z.raw,z.atom,z.reopen,z.estimates,z.abort,
                  z.miss,z.ignored,z.swaps,z.menus,z.menu_hits,z.leaves,e,full,borrow,hp,assigned,invalid],
            "counter":self.count_d,"law":self.pool12.as_ref().map(|v|&v.laws)});
        let mut stream=std::fs::OpenOptions::new().append(true).create(true).open(file).unwrap();
        let mut data=serde_json::to_vec(&record).unwrap();data.push(10);stream.write_all(&data).unwrap();
    }
}
