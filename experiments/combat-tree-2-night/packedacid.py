"""The compressed dose is opt-in. It cannot run in exact modes."""
from build1 import replace as patch
def host(v,local):
    key='    fn rotate_acid(&self,law:&[Outcome])->Option<Vec<usize>>{'
    v=patch(v,key,'}\n'+local('packedacid')+'\nimpl Search2<\'_>{\n'+key)
    key='        let (law,rep)=self.retrieve(id,f)?;'
    v=patch(v,key,'''        if self.cfg.study&65536!=0 && f.m.state.x[377]==197 && f.m.state.x[FORK]==215{
            assert!(matches!(self.cfg.mode,10|16) && self.cfg.groups>0 && self.cfg.por>0);
            return self.compressed_dose(i,j)
        }
'''+key)
    v=patch(v,'if c.link==NIL && c.law.id!=c.source{\n                self.post(q,i,j,k);','if c.link==NIL && c.source!=NIL && c.law.id!=c.source{\n                self.post(q,i,j,k);')
    v=patch(v,'assert_eq!(q.len(),16038);','assert_eq!(q.len(),if self.cfg.study&65536!=0{594}else{16038});')
    key='        if self.cfg.flags&2!=0{\n            for a in q {'
    v=patch(v,key,'''        if self.cfg.study&65536!=0{
            if self.cfg.flags&2!=0{self.dump_compact(&q)}
            return
        }
'''+key)
    return v
