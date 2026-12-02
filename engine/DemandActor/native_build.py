"""Build an isolated greedy evaluator; frozen simulation and original model files are read-only."""
import shutil, subprocess, os
from demand_config import *
import native_jobs  # Initialize the frozen native build module path.
from build import BUILD
TARGET=assets.resolve("engine-builds/"+name)
EXE=TARGET/"target/release/rep4a1.exe"
def replace(path,old,new):
    s=path.read_text(encoding="utf8")
    assert s.count(old)==1,old
    path.write_text(s.replace(old,new),encoding="utf8")

def build():
    engine=TARGET/"engine"
    shutil.copytree(BUILD/"engine",engine,dirs_exist_ok=True)
    from hp_observer import install
    install(engine,TARGET)
    model=engine/"src/capacity/model.rs"
    with model.open("a",encoding="utf8") as f:f.write((HERE/"adapter.rs").read_text())
    # Add after the complete R3 logit. Without a head the original math is identical.
    token="self.readout.run(&future)[0]+adjustment});"
    replace(model,token,token+"""
            if let Some(q)=query { if let Some(delta)=demand_score(&q){*logits.last_mut().unwrap()+=delta;} }
""")
    src=engine/"src/bin/collect.rs"
    anchor='        let task = job["task"]'
    replace(src,anchor,'''        use spire_engine::capacity::model::{load_demand,set_demand};
        let head_path=work.join("demand.json");
        load_demand(if job["use_head"]==true {Some(&head_path)}else{None});
        let goal=job["goal"].as_array().map(|g|[g[0].as_i64().unwrap(),g[1].as_i64().unwrap()]);
        let begin=job["script"].as_array().map_or(0,Vec::len);
        let (mut damage,mut loss)=(0i64,0i64);
        let mut closed=false;
'''+anchor)
    anchor='            let pred=if let Some(pol)=other'
    replace(src,anchor,'''            let demand=goal.filter(|_|combat && steps>=begin && !closed)
                .map(|[a,l]|[(a-damage).max(0),l-loss]);
            set_demand(demand.map(|d|if job["neutral"]==true {[0.,0.]} else {[d[0] as f32,d[1] as f32]}));
'''+anchor)
    anchor='            assert!(EXPECT_C.with'
    replace(src,anchor,'''            if let Some(dem)=demand {
                let s=detailed.last_mut().unwrap(); s["remaining"]=json!(dem);
                let before=s["enemy_ids"].as_array().unwrap();
                let after=d.environment().roster_identity().unwrap_or_default();
                for segment in s["events"].as_array().unwrap() {
                    let boundary=segment[0].as_i64().unwrap()!=-2;
                    for hit in segment[1].as_array().unwrap() {
                        let amount=(hit[2].as_i64().unwrap().max(0)-hit[3].as_i64().unwrap().max(0)).max(0);
                        if hit[1]=="rep9d_hp"{loss+=amount;}
                        else if hit[1]=="player"{continue;}
                        else if before.contains(&hit[0]) || after.contains(&(hit[0].as_u64().unwrap() as u32)){damage+=amount;}
                    }
                    if boundary {closed=true;break;}
                }
            }
'''+anchor)
    infra=REPO.parent/"infra3a-tools"
    bins=next((infra/"build-rustup/toolchains").glob("*/bin"))
    env=dict(os.environ,PATH=str(bins)+os.pathsep+os.environ["PATH"],CARGO_HOME=str(infra/"build-cargo"),
             CARGO_TARGET_DIR=str(TARGET/"target"),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(bins.parent.rglob("*gcc.exe"))))
    subprocess.run([bins/"cargo.exe","--config",infra/"local.toml","build","--offline","--release","--features","rep3-probe","--bin","rep4a1","--manifest-path",engine/"Cargo.toml"],env=env,check=True)
if __name__=="__main__":build()
