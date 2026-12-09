"""Give research-only legal OV menus an optional public host scorer."""
import shutil
from pathlib import Path

from op_paths import BUILD, OUT, OV, open_pin, pin, read, save, sha
from build21 import change, compile_native


HOOK='''            if job["ov_control"]==true && ov_decision["kind"]!="fixed" {
                assert!(ov_epsilon==0 && ov_decision["base"]==native);
                let public=spire_engine::outer_value::snapshot(&d,&frame);
                let clock=Instant::now();
                println!("{}",json!({"ov_menu":{"public":public,"nodes":v.map,
                    "decision":ov_decision,"step":steps}}));
                std::io::stdout().flush().unwrap();
                let mut line=String::new();
                std::io::stdin().read_line(&mut line).unwrap();
                let selected=line.trim().parse::<usize>().unwrap();
                assert!(v.masked!=Some(selected));
                assert!(ov_decision["candidates"].as_array().unwrap().iter().any(|a|a["id"]==selected));
                native=selected;
                inference_ns+=clock.elapsed().as_nanos() as u64;
            }
'''


def build():
    prior=read(OV/"native-collector.json")
    source=open_pin(prior["source"])
    root=BUILD/"collector"
    if not root.exists():
        shutil.copytree(source.parents[2],root)
    cargo=root/"Cargo.toml"
    name="rep20_ov_deploy"
    generated=change((source.parents[2]/"Cargo.toml").read_text("utf8"),'name="rep20_ov_collector"',f'name="{name}"')
    if cargo.read_text("utf8")!=generated:
        cargo.write_text(generated,"utf8")
    target=root/"src/bin/collect.rs"
    anchor='            (native,ov_decision)=spire_engine::outer_value::explore(&d,&frame,native,&opts,&cards,ov_epsilon,&mut ov_rng);\n'
    generated=change(source.read_text("utf8"),anchor,anchor+HOOK)
    if target.read_text("utf8")!=generated:
        target.write_text(generated,"utf8")
    exe=compile_native(cargo,name,4,BUILD/"target")
    proof=read(OV/"native-proof.json")["binary"]
    open_pin(proof)
    save(OUT/"native.json",dict(collector=pin(exe),proof=proof,wire=pin(target),parent=prior["binary"],
                               source=prior["source"],recipe=sha(Path(__file__))))


if __name__=="__main__":
    build()
