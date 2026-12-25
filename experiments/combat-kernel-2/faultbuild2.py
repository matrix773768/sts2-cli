"""Development only. Synthetic overflow and stale handles never enter the measured release."""
from variant2 import *
def change(src,profile):
    expanded(src,profile)
    p=src/'src';f=p/'entity_input/frame.rs'
    f.write_text(f.read_text('utf8')+'''
impl Driver{
    pub fn bad_revision(&mut self){self.env.revision^=1;}
    // Diagnostic-only condition. Construct a packed hand and two public pins on a blindfolded copy.
    pub fn filled(&mut self)->bool{
        let c=self.env.rm.combat.as_mut().unwrap();
        let p=&mut c.player;
        if !p.pinned_top.is_empty()||!p.pinned_bottom.is_empty()||p.draw.len()+p.hand.len()<12||c.pending_choice.is_some(){return false}
        while p.hand.len()<10{p.hand.push(p.draw.pop().unwrap());}
        p.pinned_top.push(p.draw[0]);p.pinned_bottom.push(*p.draw.last().unwrap());
        true
    }
}
''','utf8')
    f=p/'bin/collect.rs'
    y=project.edit(f.read_text('utf8'),'let reason=if k&128', '''let reason=if k&2048!=0 && actions.len()>=2 && frame.frame().view().combat.unwrap().hand.len()>0{3}
               else if k&4096!=0 && actions.len()>=2 && u32::MAX.checked_add(1).is_none(){4}
               else if k&128''')
    f.write_text(y,'utf8')
    f=p/'bin/kernel.rs'
    y=project.edit(f.read_text('utf8'),'if self.n==3{return blocks(edges)}','if self.n==3{return blocks(edges)} if self.n==4{return stress(edges)}')
    f.write_text(y+'\n'+(HERE/'stress.rs').read_text('utf8'),'utf8')
if __name__=='__main__':project.build(K,sys.argv[1],change,True)
