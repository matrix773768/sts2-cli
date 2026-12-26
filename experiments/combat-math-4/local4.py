from ctx4 import *
def revise(src,tag):
    def one(a,b):
        nonlocal src
        assert src.count(a)==1,a
        src=src.replace(a,b)
    one('struct Search{program:Program,','''struct Search{program:Program,
        races:HashMap<(B,u8,bool,bool),f64>, correct:HashMap<(G,B),f64>,''')
    one('fn main(){',(H4/'local.rs').read_text()+'\nfn main(){')
    one('fn leaf(&self,g:G,b:B)->f64{','fn leaf(&self,g:G,b:B,local:f64)->f64{')
    one('sum+=alive*(incoming-3.4-bonus*1.65).max(0.5);','''if k==0 && local>=0. {
                sum+=if x*y>0.{alive*(hit as f64-local-3.4-bonus*1.65).max(0.5)}
                    else if hit==0{0.}else{(1.-local/(hit as f64))*(hit as f64-3.4-bonus*1.65).max(0.)};
            }else{sum+=alive*(incoming-3.4-bonus*1.65).max(0.5);}''')
    one('if self.model==0{return Ok(0.)}', '''if self.model==0{return Ok(0.)}
            if self.model>=8{
                if let Some(&v)=self.correct.get(&(g,b)){return Ok(v)}
                let paid=self.event(g,b);
                let v=self.leaf(g,b,paid);
                self.correct.insert((g,b),v);self.count[3]+=1;self.count[4]+=1;
                if self.trace {self.events.push((g,b,paid))}
                return Ok(v)
            }''')
    one('let v=self.leaf(g,b);','let v=self.leaf(g,b,-1.);')
    one('if reason==0{shallow}else{','''if reason==0{shallow}else if kind>=8{
                z.pick(2,g,h,b,e,d).unwrap_or_else(|_|{fallback=1;shallow})
            }else{''')
    if tag=='fast':
        one('self.model==8','self.model==8||self.model==10')
        one('assert_eq!(t,2);','''assert_eq!(t,2);
            if kind==10{
                let start=Instant::now();(hits,reason)=forecast(g,h,e,z.a);gate_ns=start.elapsed().as_nanos();
                let result=if reason!=0{z.pick(2,g,h,b,e,d)}else{Err(())};
                match result{
                    Ok(ans)=>ans,
                    Err(())=>{
                        fallback=if reason==0{0}else{1};
                        if x[0]!=0{base=Search{program:Program::lower(deck(z.a)),a:z.a,model:2,..Search::default()}}
                        base.visits=0;base.hits=0;base.edges=0;base.hp=z.hp;base.left=2_000_000;base.count=[0;10];
                        shallow=base.pick(2,g,h,b,e,d).unwrap();shallow
                    }
                }
            }else{''')
        one('let mut nodes=z.visits','PLACEHOLDER let mut nodes=z.visits')
        one('};\n        PLACEHOLDER','}};\n       ')
        one('if reason==0{shallow}else if kind>=8{','''if kind==11{
                z.left=base.visits.saturating_sub(1);
                z.pick(3,g,h,b,e,d).unwrap_or_else(|_|{fallback=1;shallow})
            }else if reason==0{shallow}else if kind>=8{''')
        # Restore the standard leaf in capped uniform D3. Isolate its own tables.
        one('if self.model>=8{','if (8..=10).contains(&self.model){')
    return src
