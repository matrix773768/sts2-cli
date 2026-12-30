"""Isolated blind continuation tester. Search implementation from DRAW-2, flags 0."""
from buildss import *
def replay(v):
    w=v['wide12.rs'].replace('fn rank(x:u64)','pub fn rank(x:u64)')
    t=once(v['tree9.rs'],' let b=f.view();let info=json!', ''' if q["book_ss"]==true{return columns_ss(q,kernel9::project(&d,&f,None)?)}
 if q["cont_ss"].is_array(){
    return continuation_ss(q,kernel9::project(&d,&f,q["audit_salt"].as_u64())?)
 }
 let b=f.view();let info=json!''')
    v['tree9.rs']=t+'\n'+(HOME/'continuation.rs').read_text('utf8')+'\n'+(HOME/'columns.rs').read_text('utf8')
    v['wide12.rs']=w
    return v
if __name__=='__main__':build(sys.argv[1],replay(source()))
