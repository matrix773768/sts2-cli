"""Extend the cold-build recipe at the public decision after a real C crossing."""
from hub7 import *
from build_f6 import once
import build7,deeper7
def patch(k,v):
    original=deeper7.update(k,v)
    if k!='src/bin/frontier6.rs':return original
    src=original.decode('utf8')
    src=once(src,'                _=>panic!("unknown continuation")','''                300..=331=>por::rank(v,6,&[]),
                _=>panic!("unknown continuation")''')
    src=once(src,'if i==0 && job.policy>0{por::pin','if i==0 && job.policy>0 && job.policy<300{por::pin')
    src=once(src,'            if job.policy>=100 {','''            if job.policy>=300 && !ended {
                assert!(job.depth==1 && i+1>=word.len());
                response.remove_key("bound");
                response["recourse"]=look7(&mut d,job);
            }
            if job.policy>=100 && job.policy<300 {'''.replace('response.remove_key("bound");','response.as_object_mut().unwrap().remove("bound");'))
    return (src+'\ninclude!("look7.rs");\n').encode()
def build(label):
    build7.transform=patch
    build7.build(label)
    root=H/('clean'if label.startswith('cold')else'build')/label
    log(root/'extra.json',dict(inline={f:digest(X/f)for f in ('bridge7.py','deeper7.py','ladder7.py',
        'forward7.rs','recourse7.rs','economy7.rs','look7.rs')}))
if __name__=='__main__':build(sys.argv[1])
