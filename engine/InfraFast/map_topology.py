"""Canonical reachable-coordinate edges for the same Act I map seeds across all three engines."""
from map_public import EXTERNAL,MENTOR
from engine_micro import build,DIR,OUT
import json,subprocess
SB=r'''
fn topology(seed:u32)->Vec<[i32;4]>{let rng=sts2_core::rng::RunRngSet::new(&format!("FAST{seed}"));let m=sts2_core::run::ActMap::generate_act1(&rng,0).unwrap();
let mut todo=vec![m.start().coord];let mut seen=std::collections::BTreeSet::new();let mut edges=Vec::new();
while let Some(c)=todo.pop(){if !seen.insert((c.col,c.row)){continue;}for t in m.point(c).unwrap().children.iter(){edges.push([c.col as i32,c.row as i32,t.col as i32,t.row as i32]);todo.push(t);}}
edges.sort_unstable();edges}
'''
SM=r'''
fn topology(seed:u32)->Vec<[i32;4]>{let v=GameVersion::V0_111_0;let mut rng=sts2_core::run_rng_set::RunRngSet::new_for(v,v.run_seed_hash(&format!("FAST{seed}")));let m=sts2_core::map_generator::generate_act_map_for(v,15,rng.map_rng(0),0,false,1,None);
let mut todo=vec![m.start.unwrap()];let mut seen=std::collections::BTreeSet::new();let mut edges=Vec::new();
while let Some(i)=todo.pop(){if !seen.insert(i){continue;}let p=&m.points[i as usize];for j in &p.children{let t=&m.points[*j as usize];edges.push([p.coord.col as i32,p.coord.row as i32,t.coord.col as i32,t.coord.row as i32]);todo.push(*j);}}
edges.sort_unstable();edges}
'''
def main():
    import hashlib
    arms={}
    for k in ["spireborn","mentor","project"]:
        code=(SB if k=="spireborn" else SM)+'fn main(){println!("{:?}",(0..256).map(topology).collect::<Vec<_>>());}'
        assert build(k,"_topology",code)==0
        data=json.loads(subprocess.check_output([DIR/f"target/release/micro_{k}_topology.exe"]))
        arms[k]=[dict(edges=len(edges),hash=hashlib.sha256(json.dumps(edges).encode()).hexdigest()) for edges in data]
    (OUT/"map-topology.json").write_text(json.dumps(arms))
if __name__=="__main__":main()
