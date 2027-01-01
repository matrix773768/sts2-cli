"""Optional wire compression. Exact Board equality, bounded to one requested batch."""
from hub7 import *
from build_f6 import once
import build7,ladder7
EXTRA=r'''
thread_local! {
    static F7_DICTIONARY:RefCell<Option<Vec<spire_engine::public::Board>>>=
        const {RefCell::new(None)};
}
fn export7(c:spire_engine::public::Board,r:&mut Value) {
    F7_DICTIONARY.with_borrow_mut(|slot|{
        if let Some(rows)=slot.as_mut() {
            let idx=match rows.iter().position(|x|x==&c){
                Some(j)=>j,None=>{let j=rows.len();rows.push(c);j}
            };
            r["index7"]=json!(idx);
        }else{r["bound"]=json!(c);}
    });
}
'''
def patch(k,v):
    raw=ladder7.patch(k,v)
    if k!='src/bin/frontier6.rs':return raw
    s=raw.decode('utf8')
    s=once(s,'                if terminal.is_none() || job.detail>0{response["bound"]=json!(c)}\n                response["c_hp"]=json!(c.hp);',
       '''                response["c_hp"]=json!(c.hp);
                if (terminal.is_none() || job.detail>0) && (job.policy<300 || job.detail>0){
                    export7(c,&mut response);
                }''')
    # Only enable the dictionary for dynamically priced requests. Reclaim before
    # returning to the live observer even if a depth cap caused unanswered samples.
    s=once(s,'    for item in keys{','''    let compress=job["pack7"]==true;
    F7_DICTIONARY.with_borrow_mut(|q|{
        assert!(q.is_none());
        if compress{assert!(run.depth>0 && run.detail==0);*q=Some(vec![]);}
    });
    for item in keys{''')
    s=once(s,'    json!({"type":"step7","columns":columns,"measure":[keys.len(),copies,setup_ns,clone_ns,por::ns(t)]})',
      '''    let bank=F7_DICTIONARY.with_borrow_mut(std::mem::take);
    if let Some(objects)=bank{
        let data=json!(objects);
        json!({"type":"step7","columns":columns,"table7":data,"measure":[keys.len(),copies,setup_ns,clone_ns,por::ns(t)]})
    }else{
        json!({"type":"step7","columns":columns,"measure":[keys.len(),copies,setup_ns,clone_ns,por::ns(t)]})
    }''')
    return (s+EXTRA).encode()
def build(label):
    build7.transform=patch
    build7.build(label)
    root=H/('clean'if label.startswith('cold')else'build')/label
    log(root/'extra.json',dict(inline={f:digest(X/f)for f in ('bridge7.py','deeper7.py','ladder7.py','speed7.py',
        'forward7.rs','recourse7.rs','economy7.rs','look7.rs')}))
if __name__=='__main__':build(sys.argv[1])
