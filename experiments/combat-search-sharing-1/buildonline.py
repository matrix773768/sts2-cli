"""Relink the online prototype directly against DRAW-2. No grid or reference code."""
from buildss import once,build,source
from envss import *
def patch(v):
    x=v['math12.rs']
    x=once(x,'flags_d:u64,count_d:', 'note_ss:serde_json::Value,flags_d:u64,count_d:')
    x=once(x,'flags_d:opt_d("D2",0),','note_ss:serde_json::Value::Null,flags_d:opt_d("D2",0),')
    x=once(x,'    self.branch2();\n    let pre=self.nodes[0].win;',
        '    self.branch2();\n    self.transport_ss(index);\n    let pre=self.nodes[0].win;')
    x=once(x,'let stats=crate::json!({"menu":entries,','let stats=crate::json!({"ss":q.note_ss,"menu":entries,')
    x=once(x,'pub(super) fn execute(){',(HOME/'share.rs').read_text('utf8')+'\npub(super) fn execute(){')
    v['math12.rs']=x
    return v
if __name__=='__main__':build(sys.argv[1],patch(source()))
