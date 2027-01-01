"""Native branch re-decision. Same physical simulator, fresh inner tickets."""
from hub7 import *
import build7,bridge7
from build_f6 import once
def update(k,v):
    raw=bridge7.patch(k,v)
    if k!='src/bin/frontier6.rs':return raw
    s=raw.decode()
    s=once(s,'    let mut estimate=por::Budget7::default();','''    let mut estimate=por::Budget7::default();
    let mut revisit=Reopen7::new(job.policy);''')
    s=once(s,'if job.policy>=2 && (i==0','if job.policy>=2 && job.policy<=63 && (i==0')
    s=once(s,'                _=>panic!("unknown continuation")','''                100..=223=>vec![revisit.root_pick(&mut d,v,i,job)],
                _=>panic!("unknown continuation")''')
    s=once(s,'            if job.detail>0{response["tape"]=json!(taped);}', '''            if job.detail>0{response["tape"]=json!(taped);}
            if job.policy>=100 {
                response["reopened"]=json!([revisit.visits,revisit.attempts,revisit.probes,
                    revisit.inner,revisit.changes]);
                if job.detail>0{response["adapt"]=json!(revisit.audit);}
            }''')
    return (s+'\ninclude!("recourse7.rs");\n').encode()
def build(label):
    build7.transform=update
    build7.build(label)
    base=H/('clean'if label.startswith('cold')else'build')/label
    log(base/'extra.json',dict(inline={f:digest(X/f)for f in ('bridge7.py','deeper7.py','forward7.rs','recourse7.rs','economy7.rs')}))
if __name__=='__main__':build(sys.argv[1])
