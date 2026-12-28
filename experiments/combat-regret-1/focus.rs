// One-sided threshold search. Never infer an upper bound from a partial pass.
// A single cheap legal route is sufficient to block a proposed increase.
// Probe alternative routes only until they have paid enough to be irrelevant.
impl Lab {
    fn lift(&mut self,g:&Game,s:State,b:u8,t:u8,target:u64)->u64{
        if s.won(){return 0}
        if b==0||s.x[121]!=0||self.full(){return self.lookup(s).lo}
        let cell=self.map.entry(s).or_default();
        let q=self.log[cell.last];
        if cell.mark==self.epoch||q.lo>=target||q.hi==q.lo{return q.lo}
        cell.mark=self.epoch;
        let goal=target.min(q.hi);
        self.m.nodes+=1;
        let Ok(view)=generation_view(g,&s)else{return q.lo};
        let here=view.as_ref().unwrap_or(g);
        let mut choices=[0;96];let n=legal(here,s,&mut choices);
        if n==0{return q.lo}
        let mut todo=Vec::with_capacity(n);
        for &a in &choices[..n]{
            let m=play(here,s,a);
            let cost=m.cost as u64*UNIT;
            self.m.edges+=1;
            if cost>=goal{continue}
            if m.state.won()||b==1 || (m.turn&&t==0){
                if cost<=q.lo{return q.lo}
            }
            let det=m.draw==0&&m.state.x[FORK]==0;
            let known=if det{cost+self.lookup(m.state).lo}else{cost};
            if known>=goal{continue}
            todo.push(((known,m.turn,!det,doses7(a),proof5::situation(&m.state).1,a),m));
        }
        todo.sort_unstable_by_key(|v|v.0);
        let mut answer=goal;
        for ((known,_,_,_,_,_),m)in todo{
            if known>=answer{continue}
            let c=m.cost as u64*UNIT;
            let mut l=known;
            if !m.state.won()&&b>1&&(t>0||!m.turn)&&!self.full(){
                let next=t-u8::from(m.turn);
                if m.draw==0&&m.state.x[FORK]==0{
                    self.m.rows+=1;
                    l=c+self.lift(g,m.state,b-1,next,answer-c);
                }else{
                    self.m.draws+=1;
                    if let Some((d,mut law))=public_law(g,m,self.width,false){
                        if law.len()<=self.width{
                            self.m.rows+=law.len()as u64;
                            law.sort_unstable_by_key(|v|std::cmp::Reverse(v.1));
                            let mut sum=0u128;
                            for (y,w)in law{
                                let need=(answer-c)as u128*d as u128;
                                if sum>=need{break}
                                let ask=(need-sum).div_ceil(w as u128).min((2000*UNIT)as u128)as u64;
                                let a=self.lift(g,y,b-1,next,ask);
                                sum+=a as u128*w as u128;
                            }
                            l=c+floor7(sum,d)
                        }else{self.m.overflow+=law.len()as u64}
                    }else{self.m.blocked+=1}
                }
            }
            answer=answer.min(l);
            if answer<=q.lo{return q.lo}
        }
        assert!(answer<=q.hi);
        let prev=self.map[&s].last;
        self.map.get_mut(&s).unwrap().last=self.log.len();
        self.log.push(Proof{lo:answer,prev,..q});
        answer
    }
    fn sweep(&mut self,g:&Game,s:State,t:u8,stop:u64){
        let start=self.used();
        if start>=stop{return}
        // Gradually raise an absolute payment target. Quotas are cumulative.
        let steps=[1,UNIT/8,UNIT/2,UNIT,3*UNIT,7*UNIT,15*UNIT,100*UNIT];
        for (i,k) in steps.iter().enumerate(){
            let u=self.lookup(s);
            if u.hi==u.lo||self.used()>=stop{break}
            self.epoch+=1;
            self.stop=start+(stop-start)*(i+1)as u64/8;
            self.lift(g,s,15+3*t,t,u.lo.saturating_add(*k));
        }
    }
}
