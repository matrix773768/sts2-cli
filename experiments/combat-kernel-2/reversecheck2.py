"""Separate non-timed migration stress for the Back interface."""
from backwork2 import *
def audit(src,profile):
    make(src,profile)
    f=src/'src/bin/ladder.rs'
    x=edit(f.read_text('utf8'),'struct Study{pad:', 'struct Study{tests:[u64;7],pad:')
    x=edit(x,'let mut t=Study{pad:', 'let mut t=Study{tests:[0;7],pad:')
    x=edit(x,'let mut next=BTreeMap::<String,Worlds>::new();','''if path.len()==1 || (self.tests[0]<80 && self.edge<self.limit && path.len()<=6) {
                self.tests[0]+=1;
                let mut pad=None;let mut ticks=[0;14];
                let shared=obs(&ws[0].1);
                let mut got=std::collections::BTreeMap::new();
                // Match both the discarded guard state and the physical successor to an untouched cold copy.
                for turn in 0..3{
                    for j in 0..ws.len().min(24) {
                        let (id,u)=&ws[if turn==1 {ws.len().min(24)-1-j}else{j}];
                        assert_eq!(obs(u),shared);
                        let mut z=None;let mut dummy=[0;14];
                        let expect=transit(u,a,&mut z,false,&mut dummy,self.old4);
                        let actual=transit(u,a,&mut pad,true,&mut ticks,self.old4);
                        assert_eq!(format!("{:?}",z),format!("{:?}",pad));
                        match (expect,actual){
                            (Ok(b),Ok(c))=>{
                                assert_eq!(format!("{:?}",b),format!("{:?}",c));assert_eq!(obs(&b),obs(&c));
                                assert_eq!(got.entry(*id).or_insert_with(||obs(&b)),&obs(&c));self.tests[1]+=1;
                            },
                            (Err(x),Err(y))=>{assert_eq!(x,y);pad=None;self.tests[2]+=1;},
                            _=>panic!("restore {:?}",path)
                        }
                        assert_eq!(sts2_core::REP12_KNOWN.with(|v|v.get()),0);
                        assert!(!sts2_core::REP12_OPEN.with(|v|v.get())&&!sts2_core::REP12_SPECULATIVE.with(|v|v.get()));
                        self.tests[5]+=u64::from(turn==1);self.tests[6]+=u64::from(ws.len()>1);
                    }
                }
                self.tests[3]+=ticks[0];self.tests[4]+=ticks[1];
            }
            let mut next=BTreeMap::<String,Worlds>::new();''')
    x=edit(x,'json!({"detail":t.tick,','json!({"order_checks":t.tests,"detail":t.tick,')
    f.write_text(x,'utf8')
if __name__=='__main__':build(K,sys.argv[1],audit)
