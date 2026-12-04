"""Compare actual public observations along the two-action tape and separately time Act I map creation."""
from engine_micro import build,DIR,OUT
from host import job_cpu
import json,subprocess,time
EXTERNAL=r'''
fn public(s:&State)->[i32;5]{let p=&s.state().player;let c=s.state().creature(p.creature);[c.hp,c.block,p.energy,p.hand.len() as i32,menu(s) as i32]}
fn map(seed:u32)->usize{let rng=sts2_core::rng::RunRngSet::new(&format!("FAST{seed}"));sts2_core::run::ActMap::generate_act1(&rng,0).unwrap().points().len()}
'''
MENTOR=r'''
fn public(s:&State)->[i32;5]{let p=&s.player;[p.current_hp,p.block,p.energy,p.hand.len() as i32,menu(s) as i32]}
fn map(seed:u32)->usize{let v=GameVersion::V0_111_0;let mut rng=sts2_core::run_rng_set::RunRngSet::new_for(v,v.run_seed_hash(&format!("FAST{seed}")));sts2_core::map_generator::generate_act_map_for(v,15,rng.map_rng(0),0,false,1,None).points.len()}
'''
MAIN=r'''
use std::{hint::black_box,time::Instant};
fn main(){
    let mut witness=Vec::new();let mut clock=0;let mut replay=0;
    for seed in 0..32{let mut s=start(seed);let mut rows=Vec::new();
        let t=Instant::now();for _ in 0..256{let mut copy=s.clone();step(&mut copy);step(&mut copy);black_box(copy);}replay+=t.elapsed().as_nanos();
        for turn in 0..3{
        rows.push(public(&s));let t=Instant::now();for _ in 0..512{black_box(public(black_box(&s)));}clock+=t.elapsed().as_nanos();
        if turn<2{check(&s);step(&mut s);}
    }witness.push(rows);}
    let t=Instant::now();let points:Vec<_>=(0..256).map(map).collect();let elapsed=t.elapsed().as_nanos();
    println!("{{\"public_ns\":{},\"public_n\":49152,\"map_ns\":{},\"map_n\":256,\"replay_ns\":{},\"replay_n\":8192,\"points\":{:?},\"states\":{:?}}}",clock,elapsed,replay,points,witness);
}
'''
def main():
    engines=["spireborn","mentor","project"]
    for k in engines:
        assert build(k,"_extra",(EXTERNAL if k=="spireborn" else MENTOR)+MAIN)==0
    rows=[]
    for rep in range(6):
        for k in engines[rep%3:]+engines[:rep%3]:
            t=time.perf_counter();cpu=job_cpu()
            v=json.loads(subprocess.check_output([DIR/f"target/release/micro_{k}_extra.exe"]))
            rows.append(dict(engine=k,rep=rep,wall=time.perf_counter()-t,cpu=job_cpu()-cpu,**v))
    (OUT/"map-public-micro.json").write_text(json.dumps(rows))
if __name__=="__main__":main()
