"""Build an instrumented sibling. Collector binaries and checkpoint seals stay immutable."""
from pathlib import Path
import shutil
import sys

world=Path(__file__).resolve().parents[3]
root=world/"rep3d-build"
dst=root/"ablation-engine"
shutil.copytree(root/"engine",dst,dirs_exist_ok=True)
p=dst/"Cargo.toml";p.write_text(p.read_text().replace("name='rep3d'","name='rep3d-factor'"))
p=dst/"src/capacity/model.rs"
s=p.read_text()
arg="scratch, reuse.is_some()"
assert s.count(arg)==1
s=s.replace(arg,'scratch, reuse.is_some() && !self.all_ports').replace("pub static_ns: u64,","pub static_ns: u64,\n    all_ports: bool,").replace("            static_ns,","            static_ns,\n            all_ports: std::env::var_os(\"REP3D_ALL_PORTS\").is_some(),")
p.write_text(s)
p=dst/"src/bin/rep3d.rs";s=p.read_text()
marker='    if args[1] == "cache-bench"'
assert s.count(marker)==1
s=s.replace(marker,'''    if args[1]=="factor" {
        let net=Net::load(&work.join("C+2"),&f,&r);
        let mut sess=Session::new(&net);
        let mut report=json!({});
        for (name, subset) in [
            ("panel",cases.iter().filter(|c|c.group=="frozen").collect::<Vec<_>>()),
            ("stress",cases.iter().filter(|c|c.name=="stress").collect())] {
            let mut times=[vec![],vec![],vec![],vec![]];
            for rep in 0..16 {
                for c in &subset {
                    let p=prepare(&c.sample,&a,&f);
                    let t=Instant::now();
                    let g=Graph::build(&c.sample,&p,&r);
                    let graph=t.elapsed().as_nanos() as u64;
                    let (_,_,ns)=sess.profile(&p,&g);
                    let (_,_,cold)=net.profile(&p,&g);
                    if rep>0 {
                        times[0].push(graph);
                        times[1].push(ns[2]);
                        times[2].push(cold[2]);
                        times[3].push(ns.iter().sum());
                    }
                }
            }
            report[name]=json!(times.map(stats));
        }
        save(&exp.join("factor.json"),&report);
        return;
    }
'''+marker);p.write_text(s)
if sys.argv[1:]==["old-graph"]:
    shutil.copyfile(world/"rep3c-build/engine/src/cross_zone/graph.rs",dst/"src/cross_zone/graph.rs")
