"""Separate diagnostic build after the holdout run. No change to the locked binary."""
from kbuild25 import *
def detail(src,profile):
    overlay(src,True)
    base=src/'src'
    f=base/'entity_input/frame.rs'
    x=f.read_text('utf8')
    x+="""
thread_local!{pub static PROBE:std::cell::Cell<[u64;6]>=const{std::cell::Cell::new([0;6])};}
pub struct Watch(pub usize,pub std::time::Instant);
impl Drop for Watch{fn drop(&mut self){
    let n=self.1.elapsed().as_nanos()as u64;
    PROBE.with(|p|{let mut a=p.get();a[self.0]+=n;p.set(a);})
}}
"""
    x=edit(x,'let menu = r.get_available_actions();','let _map=Watch(2,std::time::Instant::now());let menu = r.get_available_actions();drop(_map);let _board=Watch(3,std::time::Instant::now());')
    x=edit(x,'let mut f = Frame {','drop(_board);let mut f = Frame {')
    x=edit(x,'history: self.env.history().to_owned(),','history:{let _history=Watch(4,std::time::Instant::now());self.env.history().to_owned()},')
    x=edit(x,'self.env.apply_public_action(a, before.combat.as_ref())?;', 'let _act=Watch(1,std::time::Instant::now());self.env.apply_public_action(a, before.combat.as_ref())?;drop(_act);')
    x=edit(x,'let mut after = self.project(reuse.then_some(before));','let _project=Watch(5,std::time::Instant::now());let mut after = self.project(reuse.then_some(before));drop(_project);')
    f.write_text(x,'utf8')
    f=f.with_name('mod.rs')
    if not f.exists():f=base/'entity_input.rs'
    f.write_text(f.read_text('utf8')+'\npub use frame::{PROBE,Watch};\n','utf8')
    f=base/'environment.rs'
    f.write_text(edit(f.read_text('utf8'),'let result = self.rm.take_action(action);','let result={let _apply=crate::entity_input::Watch(0,std::time::Instant::now());self.rm.take_action(action)};'),'utf8')
    f=base/'bin/kernel.rs';x=f.read_text('utf8')
    x=edit(x,'    kind: usize,','    kind: usize,\n    draw: bool,')
    x=edit(x,'            kind: 0,','            kind: 0,\n            draw:false,')
    x=edit(x,'e.kind = kind(m).0;', 'e.kind = kind(m).0;e.draw=n>0;')
    x=edit(x,'let mut counts = [[0usize; 6]; 4];','''let mut counts = [[0usize; 6]; 4];
        let mut rows=vec![];
        use spire_engine::entity_input::PROBE;
        for rd in 0..3{
            let mut grid=[[[0u64;10];6];10];
            set(false);
            for j in 0..edges.len(){
                let e=&edges[if rd==1{edges.len()-1-j}else{j}];
                let v=e.f.view();let b=v.combat.unwrap();let a=v.menu[e.f.native_index(e.i).unwrap()];
                let ty=if b.choice.is_some(){5}else{match a{
                    EndTurn=>6,
                    PlayCard{hand_idx,..}=>{
                        let card=&b.hand[hand_idx];
                        if e.kind==3{3}else if e.draw{4}else if card.kind=="StrikeIronclad"{0}
                        else if card.kind=="DefendIronclad"{1}else if card.card_type=="Power"{2}
                        else if card.card_type=="Attack"{7}else{8}
                    },
                    _=>9,
                }};
                let mut d=e.d.clone();
                PROBE.with(|p|p.set([0;6]));
                let before=crate::allocs();let t0=Instant::now();
                let (result,known,_)=advance(&mut d,&e.f,e.i);
                let w=t0.elapsed().as_nanos() as u64;
                let after=crate::allocs();
                let timers=PROBE.with(|p|p.get());
                assert_eq!(kind(&result).0,e.kind);assert_eq!(known>0,e.draw);
                let line=&mut grid[ty][e.kind];line[0]+=1;line[1]+=w;
                for i in 0..6{line[2+i]+=timers[i]}
                line[8]+=after[0]-before[0];line[9]+=after[1]-before[1];
                std::hint::black_box(&result);
            }
            rows.push(grid)
        }
        return json!({"checks":self.checks,"rows":rows,"bytes":[std::mem::size_of::<Driver>(),std::mem::size_of::<State>(),std::mem::size_of::<Frame>(),std::mem::size_of::<sts2_core::PlayerCombatState>(),std::mem::align_of::<State>()]});''')
    f.write_text(x,'utf8')
if __name__=='__main__':build(OUT,sys.argv[1],detail,True)
