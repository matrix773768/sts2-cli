"""Build diagnostic-only copies for a public-root conditional intervention."""
import shutil

from run import ASSET, open_pin, output, pin, read, save
from rank_native import HISTORY
from build21 import change, compile_native

START = '''    let start=driver.observe();
    let root=json!({"entry_hp":start_hp,"source":inventory(original,&frame),"entered":inventory(driver.environment(),&start),
        "initial":public_frame(&start),"encounter":enc.id,"room":driver.environment().encounter().unwrap().1});'''

ROOTED = '''    let mut start=driver.observe();
    let entered=inventory(driver.environment(),&start);
    let mut tactical=Value::Null;
    if let Some(request)=q.get("rank01_root") {
        let tape=request["prefix"].as_array().ok_or("rank01_prefix")?;
        let k=request["key"].as_u64().ok_or("rank01_key")?;
        let (restored,at)=replay(driver,tape)?;
        if at.view().combat.is_none() || restored.environment().outcome().is_some() {
            return Err("rank01_not_live_combat");
        }
        let public=public_frame(&at);
        driver=Driver::from_environment(restored.environment().paired_world(k));
        start=driver.observe();
        if public_frame(&start)!=public || start.view().run.deck!=at.view().run.deck {
            return Err("rank01_changed_public_root");
        }
        tactical=json!({"prefix_steps":tape.len(),"key":k});
    }
    let mut root=json!({"entry_hp":start_hp,"source":inventory(original,&frame),"entered":entered,
        "initial":public_frame(&start),"encounter":enc.id,"room":driver.environment().encounter().unwrap().1});
    if !tactical.is_null() {root["rank01_root"]=tactical;}'''


def build(source, source_exe, old_bin, name):
    open_pin(source_exe)
    tree=output()/name
    shutil.copytree(source,tree)
    outer=tree/"src/outer_build.rs"
    outer.write_bytes(change(outer.read_text("utf8"), START, ROOTED).encode())
    cargo=tree/"Cargo.toml"
    cargo.write_bytes(change(cargo.read_text("utf8"),f'name="{old_bin}"',f'name="{name}"').encode())
    exe=compile_native(cargo,name,4,output()/"target")
    return dict(binary=pin(exe),parent=source_exe,changed=[pin(outer),pin(cargo)])


def main():
    collector=HISTORY/"native-query-v4"
    verifier=ASSET/"experiment-logs/rep22-act2-1/hive-progress-v1"
    collector_art=read(collector/"artifact.json")
    verifier_art=read(verifier/"artifact.json")
    for reference in [*collector_art["source"],*verifier_art["source"]]:
        open_pin(reference)
    save(output()/"artifact.json",dict(
        collector=build(collector/"source",collector_art["binary"],"rep22_act2_0","rank01_counter_collect"),
        verifier=build(verifier/"source",verifier_art["binary"],"rep22_act2_hive_progress","rank01_counter_proof"),
        parents=[pin(collector/"artifact.json"),pin(verifier/"artifact.json")]))


if __name__=="__main__":
    main()
