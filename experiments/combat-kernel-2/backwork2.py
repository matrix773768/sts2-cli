"""Reuse only the guarded clone workspace. Preserve the undeferred physical edge and both native checks."""
from host2 import *
from kbuild25 import edit,build
def make(src,profile):
    sys.path.insert(0,str(D1))
    import sixbuild25
    sixbuild25.large(src,profile)
    f=src/'src/bin/ladder.rs'
    assert fh(f)==fh(DEEP/'build/e4/source/src/bin/ladder.rs')
    x=f.read_text('utf8')
    # Reuse across siblings at the same public history, and across subtrees if run-side data agree.
    x=edit(x,'fn transit(r:&RunManager,a:RunAction)->Result<RunManager,i32>{\n    let mut probe=r.clone();','''fn transit(r:&RunManager,a:RunAction,pad:&mut Option<RunManager>,hot:bool,m:&mut [u64;14],old4:bool)->Result<RunManager,i32>{
    assert!(!sts2_core::REP12_OPEN.with(|v|v.get()) && !sts2_core::REP12_SPECULATIVE.with(|v|v.get()));
    assert_eq!(sts2_core::REP12_KNOWN.with(|v|v.get()),0);
    let t=Instant::now();
    if hot && pad.as_ref().is_some_and(|v|v.phase()==Phase::Combat&&v.combat.as_ref().is_some_and(|s|!s.is_over)&&v.run_state==r.run_state){
        pad.as_mut().unwrap().combat=r.combat.clone();m[0]+=1;
    }else{*pad=Some(r.clone());m[1]+=1;}
    let probe=pad.as_mut().unwrap();
    m[2]+=por::ns(t);let t=Instant::now();''')
    x=edit(x,'    let mut won=None;','    m[3]+=por::ns(t);let mut won=None;')
    x=edit(x,'    let mut step=r.clone();','    let t=Instant::now();let mut step=r.clone();m[4]+=por::ns(t);let t=Instant::now();')
    x=edit(x,'    if let Some(hp)=won{','    m[5]+=por::ns(t);m[6]+=1;if let Some(hp)=won{')
    # No RNG replacement. Compare copies only for the historical code-7 diagnosis.
    x=edit(x,'s.run_rng=live.run_rng.clone();s.rng=live.rng.clone();\n        return Err(if s==live{-7}else{-4})','''if old4{return Err(-4)}
        let mut test=s.clone();
        test.run_rng=live.run_rng.clone();test.rng=live.rng.clone();
        return Err(if test==*live{-7}else{-4})''')
    x=edit(x,'struct Study{','struct Study{pad:Option<RunManager>,hot:bool,old4:bool,tick:[u64;14],')
    x=edit(x,'let mut t=Study{','let mut t=Study{pad:None,hot:q["hot"]==1,old4:q["old4"]==true,tick:[0;14],')
    x=edit(x,'let state=if self.edge>=self.limit{Err(-5)}else{self.edge+=1;transit(prior,a)};', '''let state=if self.edge>=self.limit{Err(-5)}else{
                    self.edge+=1;
                    self.tick[9]+=path.len()as u64;
                    self.tick[10]=self.tick[10].max(path.len()as u64);
                    let result=transit(prior,a,&mut self.pad,self.hot,&mut self.tick,self.old4);
                    if !self.hot || result.is_err(){self.pad=None;}
                    result
                };''')
    x=edit(x,'let k=if ws.len()==1{String::new()}else{obs(&v)};', '''let t=Instant::now();let k=if ws.len()==1{String::new()}else{self.tick[8]+=1;obs(&v)};
                        self.tick[7]+=por::ns(t);''')
    x=edit(x,'    t.expand(ws,&mut Vec::new());','''    let start=Instant::now();let cpu=front::ticks();
    t.expand(ws,&mut Vec::new());
    drop(t.pad.take());let z=front::ticks();
    t.tick[11]=por::ns(start);t.tick[12]=z.0-cpu.0;t.tick[13]=z.1-cpu.1;''')
    x=edit(x,'json!({"sets":','json!({"detail":t.tick,"sets":')
    f.write_text(x,'utf8')
if __name__=='__main__':build(K,sys.argv[1],make)
