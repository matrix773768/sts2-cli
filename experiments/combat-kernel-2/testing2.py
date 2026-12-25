from hotbuild2 import *
def test_overlay(src,profile):
    assert profile
    hot(src,profile)
    p=src/'src';f=p/'entity_input/frame.rs';x=f.read_text('utf8')
    x+="""
thread_local!{pub static GAUGE:std::cell::Cell<[u64;6]>=const{std::cell::Cell::new([0;6])};}
pub fn inc(i:usize,n:u64){GAUGE.with(|p|{let mut a=p.get();a[i]+=n;p.set(a);})}
pub struct Watch(pub usize,pub std::time::Instant);
impl Drop for Watch{fn drop(&mut self){inc(self.0,self.1.elapsed().as_nanos()as u64)}}
"""
    x=edit(x,'        let r = &self.env.rm;\n        let points','        inc(1,1);let _project=Watch(4,std::time::Instant::now());let r = &self.env.rm;\n        let points')
    x=edit(x,'        let menu=r.get_available_actions();','''        let _project=Watch(4,std::time::Instant::now());
        inc(2,1);let menu=r.get_available_actions();''')
    f.write_text(x,'utf8')
    f=f.with_name('mod.rs')
    f.write_text(f.read_text('utf8')+'\npub use frame::{GAUGE,Watch,inc};\n','utf8')
    f=p/'environment.rs'
    x=edit(f.read_text('utf8'),'let result = self.rm.take_action(action);','let result={let _tick=crate::entity_input::Watch(0,std::time::Instant::now());self.rm.take_action(action)};')
    f.write_text(x,'utf8')
    f=p/'public.rs'
    x=edit(f.read_text('utf8'),'pub fn board(s: &CombatState) -> Board {','pub fn board(s: &CombatState) -> Board {crate::entity_input::inc(3,1);')
    x=edit(x,'{return board(s)}','{crate::entity_input::inc(5,1);return board(s)}')
    f.write_text(x,'utf8')
    f=p/'bin/kernel.rs';x=f.read_text('utf8')
    x=edit(x,'    kind: usize,','    kind: usize,\n    draw: bool,')
    x=edit(x,'            kind: 0,','            kind: 0,\n            draw:false,')
    x=edit(x,'e.kind = kind(m).0;', 'e.kind = kind(m).0;e.draw=n>0;')
    x=edit(x,'let edges = &self.edges;','let edges = &self.edges;if self.n==3{return blocks(edges)}')
    x=edit(x,'    sts2_core::combat_loop::REP9B_PRE_DRAW.with(|v| v.set(Some(planning_boundary)));','''    motion(d,b,i,false)
}
fn motion(d:&mut Driver,b:&Frame,i:usize,quick:bool)->(Move,usize,Option<State>){
    sts2_core::combat_loop::REP9B_PRE_DRAW.with(|v| v.set(Some(planning_boundary)));''')
    x=edit(x,'|| d.step(b, i)','|| if quick{d.vstep(b,i)}else{d.step(b,i)}')
    f.write_text(x+'\n'+(HERE/'edge2.rs').read_text('utf8'),'utf8')
    f=f.with_name('collect.rs');x=f.read_text('utf8')
    x=edit(x,'let init_clock=Instant::now();let mut shell=', '''let changed;
    let root=if nq.kernel&512!=0{
        changed=Driver::from_environment(root.environment().paired_world(919191919));&changed
    }else{root};
    let mut pathlog=Vec::new();
    let init_clock=Instant::now();let mut shell=''',2)
    x=edit(x,'actions.push(next);out.transitions+=1;', '''actions.push(next);out.transitions+=1;
            if k&1024!=0 {pathlog.push(json!([&actions,format!("{:?}",before.view().menu),before.view().masked,binding()]));}''',2)
    x=edit(x,'if nq.micro!=0 {extra["micro"]','if k&1024!=0{ extra["audit2"]=json!(pathlog); }\n    if nq.micro!=0 {extra["micro"]',2)
    f.write_text(x,'utf8')
