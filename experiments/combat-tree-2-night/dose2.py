"""Single-edge D1 census for the potion, and two public quadrature variants."""
from build1 import replace as patch
def host(v,local):
    k='        q.branch2();\n        q.emit(at.elapsed().as_nanos(),cmd!="grove");'
    v=patch(v,k,'''        if cfg.flags&512!=0{
            assert!(cmd=="vine"&&s.x[377]==197&&s.x[26]==53&&n==0);
            q.dose(at);return
        }
'''+k)
    k='        if law.len()>limit{'
    v=patch(v,k,'''        if law.len()==16038 && self.cfg.groups!=0 && self.cfg.study&49152!=0{
            if let Some(v)=self.rotate_acid(law){
                self.z.fuel+=law.len()as u64*340;
                self.z.group_ns+=at.elapsed().as_nanos();return v
            }
        }
'''+k)
    k='impl Search2<\'_>{\n    fn can('
    return patch(v,k,local('dose')+'\n'+k)
