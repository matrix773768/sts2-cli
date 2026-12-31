// The number of unseen hands fixes the treatment of *each* immediate branch.
// The outer commitment is revised only at a true public information boundary.
impl PairActor{
    fn value_at(&mut self,s:Hand,y:Point,depth:u8)->Choice{
        let mut c=Choice{y,..Choice::default()};
        let hp=y.left(s.g.hp);
        if hp==[0,0]{return c}
        if y.extra>0{
            extra_duo(self.rules.a,s,y,|u,w|{
                let key=(u,depth);
                let q=if let Some(v)=self.by_depth.get(&key){*v}else{
                    let v=self.choose(u,depth,true).quote;
                    self.by_depth.insert(key,v);v
                };
                c.quote+=w*q;
            });
        }else{
            let paid=pays(hp,enemy(self.i,s.g.z).hit,s.d+y.guard,false);
            c.paid=paid as u8;c.quote=paid+self.pre(y.next(s),depth);
        }
        c
    }
    fn staged(&mut self,s:Hand)->Choice{
        let mut shortlist=vec![];
        for &y in self.menus.options(s,true).iter(){
            if !y.available(s.g.hp){continue}
            let c=self.value_at(s,y,1);
            if y.left(s.g.hp)==[0,0]{return c}
            shortlist.push((c,0.))
        }
        let order=|&(x,_):&(Choice,f64),&(y,_):&(Choice,f64)|{
            if better(&x,&y,s){std::cmp::Ordering::Less}
            else if better(&y,&x,s){std::cmp::Ordering::Greater}else{std::cmp::Ordering::Equal}
        };
        shortlist.sort_by(order);
        let best=shortlist[0].0;
        let mode=self.arm.as_bytes()[0];
        let mut selected=vec![];let mut laws=vec![];
        for (c,_)in shortlist{
            if c.quote>best.quote+2.5 {break}
            let mut q=vec![];
            let next=consume(self.i,self.rules.a,s,c,|v,p|q.push((v,p.to_bits())));
            let law=(next,c.paid,q);
            if laws.contains(&law){continue}
            laws.push(law);selected.push((c,c.quote));
            if selected.len()==4{break}
        }
        if selected.len()==1{return best}
        self.visits+=1;
        for p in &mut selected{p.0=self.value_at(s,p.0.y,2)}
        selected.sort_by(order);
        let (x,i)=selected[0];let (y,j)=selected[1];
        let movement=((y.quote-x.quote)-(j-i)).abs();
        let limit=match mode{
            b'P'=>return x,
            b'Q'=>0.50,
            b'L'=>0.12+(0.5*movement).min(1.38),
            b'N'=>if x.y.left(s.g.hp).contains(&0)||y.y.left(s.g.hp).contains(&0){0.5}else{0.},
            _=>unreachable!()
        };
        if y.quote-x.quote>limit||limit==0.{return x}
        self.refined+=1;
        let left=self.value_at(s,x.y,3);
        let right=self.value_at(s,y.y,3);
        if better(&right,&left,s){right}else{left}
    }
}
