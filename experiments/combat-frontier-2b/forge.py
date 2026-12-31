"""Source adapters for isolated native experiments. All combat rules are pinned by build10."""
from facility import *
import direct_build as db
once=ref.build.once
def source(tag):
    s=db.direct(tag).decode()
    s=once(s,'    if opt.get("direct").is_some(){','''    if opt.get("recourse").is_some(){
        return recourse(root,v,step,plans,best,original,salt,opt,attempts)
    }
    if opt.get("direct").is_some(){''')
    return s.encode()+b'\n'+(X/'recourse.rs').read_bytes()
def make(tag,look=source,combo=db.direct_combo,host=db.host_overlay):
    assert tag.startswith('g')and tag not in ('g2','g3','g4')
    result=bind(nb.make,BASE=OUT/'build',SOURCE=OUT/'build/src',OUT=OUT,guard=guard,verify=check,
                overlay=host,paint=look,combo=combo,save_native=put)
    result(tag)
    h=binary(tag)
    put('build/'+tag+'/bundle.json',dict(tag=tag,compiled=h,changes={s.name:digest(s)for s in X.glob('*.rs')},files=[digest(X/'forge.py')]))
if __name__=='__main__':make(sys.argv[1])
